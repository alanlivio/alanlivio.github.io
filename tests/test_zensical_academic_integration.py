from pathlib import Path
import jinja2
import yaml
import pytest

try:
    import tomllib
except ImportError:
    import tomli as tomllib


class MockTemplateLoader(jinja2.BaseLoader):
    def __init__(self, template_dir):
        self.template_dir = Path(template_dir)
        self.fs_loader = jinja2.FileSystemLoader(str(self.template_dir))

    def get_source(self, environment, template):
        if template == "base.html":
            return (
                "{% block extrahead %}{% endblock %}{% block site_nav %}{% endblock %}{% block content %}{% endblock %}{% block scripts %}{% endblock %}",
                "base.html",
                lambda: True,
            )
        if template == "partials/nav.html":
            return "", template, lambda: True
        if template.startswith(".icons/"):
            return '<svg class="mock-icon"></svg>', template, lambda: True
        return self.fs_loader.get_source(environment, template)


class DummyPage:
    def __init__(
        self, template="opensource.html", url="", title="", content="", meta=None
    ):
        self.url = url
        self.title = title
        self.content = content
        self.meta = meta if meta is not None else {"template": template}


@pytest.fixture(scope="module")
def website_dir():
    return Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def config(website_dir):
    config_path = website_dir / "zensical.toml"
    with open(config_path, "rb") as f:
        return tomllib.load(f)


@pytest.fixture(scope="module")
def theme_dir(website_dir, config):
    theme_custom_dir = config["project"]["theme"]["custom_dir"]
    return (website_dir / theme_custom_dir).resolve()


@pytest.fixture(scope="module")
def jinja_env(theme_dir):
    env = jinja2.Environment(
        loader=MockTemplateLoader(theme_dir),
        autoescape=False,
    )
    env.filters["url"] = lambda x: x
    env.globals["page"] = DummyPage()
    return env


def parse_frontmatter(website_dir, doc_rel_path):
    doc_path = website_dir / doc_rel_path
    assert doc_path.is_file()
    with open(doc_path, "r", encoding="utf-8") as f:
        content = f.read()
    parts = content.split("---", 2)
    assert len(parts) >= 3, f"Missing YAML frontmatter in {doc_rel_path}"
    meta = yaml.safe_load(parts[1])
    body = parts[2]
    return meta, body


def test_zensical_toml_points_to_zensical_academic(config, theme_dir, website_dir):
    assert theme_dir.is_dir()
    required_templates = [
        "about.html",
        "cv.html",
        "opensource.html",
        "projects.html",
        "team.html",
        "partials/render_cards.html",
        "partials/render_github_stars_forks.html",
        "partials/render_team.html",
    ]
    for template_name in required_templates:
        template_path = theme_dir / template_name
        assert template_path.is_file(), f"Missing template: {template_name}"

    assert (theme_dir / "js" / "academic.js").is_file()

    markdown_extensions = config["project"].get("markdown_extensions", {})
    assert "zensical.extensions.macros" not in markdown_extensions


def test_zensical_toml_academic_metadata(config, website_dir):
    extra = config["project"]["extra"]
    assert "academic" in extra
    academic = extra["academic"]

    required_fields = [
        "name",
        "role",
        "email",
        "homepage",
        "cv_file",
        "shortbio",
        "photo",
        "interests",
        "applications",
        "experience",
        "education",
        "accomplishments",
    ]
    for field in required_fields:
        assert field in academic, f"Missing required academic field: {field}"

    photo_path = website_dir / "docs" / academic["photo"]
    assert photo_path.is_file(), f"Missing academic photo asset: {photo_path}"
    assert academic["cv_file"] == "cv.pdf"

    assert isinstance(academic["interests"], list)
    assert isinstance(academic["applications"], list)
    assert isinstance(academic["experience"], list)
    assert isinstance(academic["education"], list)
    assert isinstance(academic["accomplishments"], list)

    for xp in academic["experience"]:
        assert "role" in xp
        assert "place" in xp
        assert "period" in xp

    for edu in academic["education"]:
        assert "course" in edu
        assert "institution" in edu
        assert "institution_full" in edu
        assert "period" in edu
        if "MSc" in edu["course"]:
            assert edu["institution"] == "UFPB"

    for acc in academic["accomplishments"]:
        assert "title" in acc
        assert "organization" in acc
        assert "year" in acc

    assert "certificates" in academic
    assert isinstance(academic["certificates"], list)
    assert len(academic["certificates"]) > 0
    for cert in academic["certificates"]:
        assert "name" in cert and cert["name"].strip()
        assert "path" in cert and cert["path"].strip()
        cert_file = website_dir / "docs" / cert["path"]
        assert cert_file.is_file(), f"Missing certificate file: {cert_file}"

    assert "social" in extra
    assert isinstance(extra["social"], list)
    for s in extra["social"]:
        assert "title" in s
        assert "link" in s
        assert "icon" in s


def test_opensource_languages_have_color_mappings(website_dir, theme_dir):
    meta, _ = parse_frontmatter(website_dir, "docs/opensource.md")
    template_content = (theme_dir / "opensource.html").read_text(encoding="utf-8")
    for section in meta.get("sections", []):
        for repo in section.get("repositories", []):
            lang = repo.get("lang")
            assert lang, f"Missing lang for repo {repo.get('name')}"
            assert (
                f'"{lang}"' in template_content
            ), f"Language '{lang}' missing from lang_colors in opensource.html"


def test_latex_cv_shares_zensical_toml(website_dir, theme_dir, config, tmp_path):
    from zensical_academic.cli import generate_academic_tex

    assert not (website_dir / "cv" / "cv.tex").exists()
    cv_tex = (theme_dir / "cv.tex").read_text(encoding="utf-8")
    generated_file = tmp_path / "generated_academic.tex"
    toml_path = website_dir / "zensical.toml"
    generate_academic_tex(toml_path, generated_file)
    generated_tex = generated_file.read_text(encoding="utf-8")
    assert "\\input{generated_academic.tex}" in cv_tex
    assert "itemize" not in cv_tex
    for macro in (
        "\\renderHighlights",
        "\\renderCertificatesFootnote",
        "\\renderExperience",
        "\\renderEducation",
        "\\renderFundingAwards",
        "\\renderSelectedPublications",
        "\\renderResearchCommittees",
        "\\renderIndustryCommittees",
        "\\renderTraining",
        "\\renderReferences",
    ):
        assert macro in cv_tex
        assert macro in generated_tex
    assert "\\cvitem" in generated_tex
    assert "itemize" not in generated_tex
    assert "luacode" not in cv_tex
    academic = config["project"]["extra"]["academic"]
    assert academic["email"] in generated_tex
    assert "\\collectionadd[github]{socials}" in generated_tex
    assert "\\collectionadd[googlescholar]{socials}" in generated_tex


def test_docs_home_uses_academic_template(website_dir):
    meta, body = parse_frontmatter(website_dir, "docs/index.md")
    assert meta.get("title") == "About"
    assert meta.get("template") == "about.html"
    assert meta.get("news")
    assert "## News" in body
    assert "<!-- NEWS_LIST -->" not in body


def test_docs_cv_uses_academic_template(website_dir):
    meta, body = parse_frontmatter(website_dir, "docs/cv.md")
    assert meta.get("template") == "cv.html"
    assert body.strip() == ""


def test_docs_opensource_uses_academic_template(website_dir):
    meta, body = parse_frontmatter(website_dir, "docs/opensource.md")
    assert meta.get("template") == "opensource.html"
    assert "sections" in meta
    assert len(meta["sections"]) > 0
    assert "<!-- ACADEMIC_TOOLS_GRID -->" in body
    assert "<!-- MULTIMEDIA_SYSTEMS_GRID -->" in body


def test_docs_projects_uses_academic_template(website_dir):
    meta, body = parse_frontmatter(website_dir, "docs/projects/index.md")
    assert meta.get("template") == "projects.html"
    assert "#phd-assigned-projects" in body
    assert "#phd-self-funded-available-projects" in body
    assert "#msc-projects" in body
    assert "#ug-projects" in body


def test_opensource_template_renders_without_macros(config, jinja_env, website_dir):
    template = jinja_env.get_template("opensource.html")
    meta, body = parse_frontmatter(website_dir, "docs/opensource.md")
    context = {
        "config": config["project"],
        "page": DummyPage(
            url="opensource/index.html",
            title=meta.get("title", ""),
            content=body,
            meta=meta,
        ),
    }
    output = template.render(context)
    assert 'id="github-repos-count">7<' in output
    assert "academic.js" in output
    assert "data-repo=" in output


def test_home_template_renders_website_academic_config(config, jinja_env, website_dir):
    template = jinja_env.get_template("about.html")
    meta, body = parse_frontmatter(website_dir, "docs/index.md")
    context = {
        "config": config["project"],
        "page": DummyPage(
            url="index.html", title=meta.get("title", ""), content=body, meta=meta
        ),
    }
    output = template.render(context)
    academic = config["project"]["extra"]["academic"]
    assert academic["name"] in output
    assert academic["role"] in output
    assert "Interests" in output
    assert "Applications" in output


def test_cv_template_renders_website_researcher_config(config, jinja_env, website_dir):
    template = jinja_env.get_template("cv.html")
    meta, body = parse_frontmatter(website_dir, "docs/cv.md")
    context = {
        "config": config["project"],
        "page": DummyPage(
            url="cv/index.html", title=meta.get("title", ""), content=body, meta=meta
        ),
    }
    output = template.render(context)
    assert "University of Reading" in output
    assert "PUC-Rio" in output
    assert "UFPB" in output
    assert "cv.pdf" in output
    assert 'data-md-type="toc"' in output
    assert 'href="#experience"' in output
    assert 'href="#education"' in output
    assert 'href="#honors-awards"' in output
    assert 'href="#certificates"' in output
    assert "HEA Certifications" in output
    assert "Summer Schools" in output
    assert "Digital Humanities Training — University of Oxford" in output
    for cert in config["project"]["extra"]["academic"]["certificates"]:
        assert cert["name"] in output
        assert cert["path"] in output


def test_docs_team_uses_academic_template(website_dir):
    meta, body = parse_frontmatter(website_dir, "docs/team.md")
    assert meta.get("title") == "Team"
    assert meta.get("template") == "team.html"
    assert "sections" in meta
    assert len(meta["sections"]) >= 1
    assert "projects/index.md" in body


def test_team_template_renders_website_phd_students(config, jinja_env, website_dir):
    template = jinja_env.get_template("team.html")
    meta, body = parse_frontmatter(website_dir, "docs/team.md")
    context = {
        "config": config["project"],
        "page": DummyPage(
            url="team/",
            title=meta.get("title", ""),
            content=body,
            meta=meta,
        ),
    }
    output = template.render(context)
    assert "PhD Students" in output
    assert "Benjamin Parkinson" in output
    assert "Benjamin Aitken" in output
    assert "projects/phd_active/bio-graphs/" in output
    assert "projects/phd_active/cv-pollinators/" in output
    assert "alt=" not in output


def test_docs_news_uses_zensical_blog_plugin(config, website_dir):
    plugins = config["project"].get("plugins", {})
    assert "blog" in plugins
    assert plugins["blog"].get("blog_dir") == "news"

    news_index = website_dir / "docs" / "news" / "index.md"
    assert news_index.is_file()
    meta, _ = parse_frontmatter(website_dir, "docs/news/index.md")
    assert meta.get("title") == "News"

    authors_file = website_dir / "docs" / "news" / ".authors.yml"
    assert authors_file.is_file()
    authors_data = yaml.safe_load(authors_file.read_text(encoding="utf-8"))
    assert "alan" in authors_data.get("authors", {})

    assert not (website_dir / "docs" / "blog").exists()
    posts_dir = website_dir / "docs" / "news" / "posts"
    post_files = sorted(posts_dir.rglob("*.md"))
    assert len(post_files) >= 5
    for post_file in post_files:
        post_meta, _ = parse_frontmatter(
            website_dir, str(post_file.relative_to(website_dir))
        )
        assert "date" in post_meta
        categories = [c.lower() for c in post_meta.get("categories", [])]
        assert "publication" not in categories
        assert "publications" not in categories
