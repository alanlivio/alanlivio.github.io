from pathlib import Path
import jinja2
import pytest
import zensical_academic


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
    def __init__(self, url="projects/", title="Projects", content="", meta=None):
        self.url = url
        self.title = title
        self.content = content
        self.meta = meta or {}


class DummyNav:
    def __init__(self, items):
        self.items = items


class DummyItem:
    def __init__(self, title, url, description="", image="", tags=None, children=None):
        self.title = title
        self.url = url
        self.meta = {"description": description, "image": image, "tags": tags or []}
        self.children = children or []


@pytest.fixture(scope="module")
def template_dir():
    return Path(zensical_academic.__file__).resolve().parent


@pytest.fixture(scope="module")
def env(template_dir):
    environment = jinja2.Environment(
        loader=MockTemplateLoader(template_dir),
        autoescape=False,
    )
    environment.filters["url"] = lambda x: x
    environment.globals["page"] = DummyPage()
    return environment


def test_all_templates_syntax(env, template_dir):
    for html_file in template_dir.glob("**/*.html"):
        with open(html_file, "r", encoding="utf-8") as f:
            source = f.read()
        env.parse(source)


def test_render_github_stars_forks(env):
    template = env.get_template("partials/render_github_stars_forks.html")
    render_fn = getattr(template.module, "render_github_stars_forks")

    repos = [
        {
            "name": "octocat/Hello-World",
            "title": "Hello-World",
            "description": "My first repository",
            "lang": "Python",
            "stars": 120,
            "forks": 35,
        },
        {
            "name": "octocat/Spoon-Knife",
            "title": "Spoon-Knife",
            "description": "Fork this repo",
            "lang": "HTML",
            "stars": 5,
            "forks": 2,
        },
    ]
    lang_colors = {"Python": "#3572A5", "HTML": "#e34c26"}

    output = render_fn(repos, lang_colors)
    assert "octocat/Hello-World" in output
    assert "My first repository" in output
    assert "120" in output
    assert "35" in output
    assert "#3572A5" in output
    assert "repo-stars-Hello-World" in output
    assert "repo-forks-Hello-World" in output
    assert "octocat/Spoon-Knife" in output


def test_render_github_stars_forks_empty(env):
    template = env.get_template("partials/render_github_stars_forks.html")
    render_fn = getattr(template.module, "render_github_stars_forks")
    output = render_fn([])
    assert 'class="repo-grid-new"' in output


def test_render_cards(env):
    template = env.get_template("partials/render_cards.html")
    render_fn = getattr(template.module, "render_cards")

    items = [
        DummyItem(
            title="Active PhD Project",
            url="projects/phd_active/topic-a/",
            description="Study on AI",
            image="assets/cover.png",
            tags=["Computer Vision", "Deep Learning"],
        ),
        DummyItem(
            title="Ignored Project",
            url="projects/other/topic-b/",
            description="Another topic",
        ),
        DummyItem(
            title="Category Group",
            url="",
            children=[
                DummyItem(
                    title="Nested Available PhD",
                    url="projects/phd_available/topic-c/",
                    description="Self funded opportunity",
                    image="https://example.com/ext.jpg",
                    tags=["Generative AI"],
                )
            ],
        ),
    ]

    output_active = render_fn(items, "phd_active")
    assert "Active PhD Project" in output_active
    assert "Study on AI" in output_active
    assert "project-card-tag" in output_active
    assert "Computer Vision" in output_active
    assert "Deep Learning" in output_active
    assert "Ignored Project" not in output_active
    assert "Nested Available PhD" not in output_active

    output_available = render_fn(items, "phd_available")
    assert "Nested Available PhD" in output_available
    assert "https://example.com/ext.jpg" in output_available
    assert "Generative AI" in output_available
    assert "Active PhD Project" not in output_available


def test_home_template_render(env):
    template = env.get_template("about.html")
    context = {
        "config": {
            "extra": {
                "academic": {
                    "name": "Dr. Jane Doe",
                    "role": "Senior Lecturer",
                    "shortbio": "Bio paragraph for researcher.",
                    "photo": "assets/photo.jpg",
                    "interests": ["Robotics", "NLP"],
                    "applications": ["Healthcare", "Space"],
                },
                "social": [
                    {
                        "title": "github",
                        "link": "https://github.com/janedoe",
                        "icon": "fontawesome/brands/github",
                    }
                ],
            }
        },
        "page": DummyPage(content="<p>Intro</p>"),
    }
    output = template.render(context)
    assert "Dr. Jane Doe" in output
    assert "Senior Lecturer" in output
    assert "Bio paragraph for researcher." in output
    assert "Robotics" in output
    assert "Healthcare" in output
    assert "https://github.com/janedoe" in output
    assert "About Me" in output
    assert "Research Interests" in output


def test_cv_template_render(env):
    template = env.get_template("cv.html")
    context = {
        "config": {
            "extra": {
                "academic": {
                    "experience": [
                        {
                            "role": "Associate Professor",
                            "place": "Sample University",
                            "url": "https://sample.edu",
                            "location": "London",
                            "period": "2020-present",
                            "description": ["Taught courses", "Led grants"],
                        }
                    ],
                    "education": [
                        {
                            "course": "PhD in Computer Science",
                            "institution": "Tech Institute",
                            "url": "https://tech.edu",
                            "period": "2015-2019",
                        }
                    ],
                    "accomplishments": [
                        {
                            "title": "Distinguished Paper Award",
                            "organization": "ACM Conference",
                            "certificate_url": "https://acm.org/cert",
                            "year": 2021,
                        }
                    ],
                    "certificates": [
                        {
                            "name": "PhD Certificate",
                            "path": "assets/certificates/phd-certificate.pdf",
                            "category": "Degrees & Transcripts",
                        },
                        {
                            "name": "FHEA Certificate",
                            "path": "assets/certificates/uor-training/FHEA.pdf",
                            "category": "Academic Training",
                        },
                    ],
                }
            }
        },
        "page": DummyPage(content=""),
    }
    output = template.render(context)
    assert "Associate Professor" in output
    assert "Sample University" in output
    assert "Taught courses" in output
    assert "PhD in Computer Science" in output
    assert "Tech Institute" in output
    assert "Distinguished Paper Award" in output
    assert "ACM Conference" in output
    assert "cv.pdf" in output
    assert 'data-md-type="toc"' in output
    assert 'href="#experience"' in output
    assert 'href="#certificates"' in output
    assert "PhD Certificate" in output
    assert "assets/certificates/phd-certificate.pdf" in output
    assert "Degrees & Transcripts" in output
    assert "FHEA Certificate" in output
    assert "assets/certificates/uor-training/FHEA.pdf" in output
    assert "Academic Training" in output


def test_opensource_template_render(env):
    template = env.get_template("opensource.html")
    meta = {
        "total_repos": 10,
        "total_stars": 250,
        "total_forks": 45,
        "sections": [
            {
                "title": "Academic Tools",
                "repositories": [
                    {
                        "name": "org/repo-a",
                        "title": "Repo A",
                        "description": "Academic tool A",
                        "lang": "Python",
                        "stars": 100,
                        "forks": 20,
                    }
                ],
            },
            {
                "title": "Multimedia Systems",
                "repositories": [
                    {
                        "name": "org/repo-b",
                        "title": "Repo B",
                        "description": "Multimedia tool B",
                        "lang": "C++",
                        "stars": 150,
                        "forks": 25,
                    }
                ],
            },
        ],
    }
    context = {
        "page": DummyPage(
            title="Open Source Repositories",
            meta=meta,
            content="<!-- ACADEMIC_TOOLS_GRID --><!-- MULTIMEDIA_SYSTEMS_GRID -->",
        )
    }
    output = template.render(context)
    assert 'id="github-repos-count">10<' in output
    assert 'id="github-stars-count">250<' in output
    assert 'id="github-forks-count">45<' in output
    assert "org/repo-a" in output
    assert "org/repo-b" in output
    assert "<!-- ACADEMIC_TOOLS_GRID -->" not in output
    assert "<!-- MULTIMEDIA_SYSTEMS_GRID -->" not in output


def test_projects_template_render(env):
    template = env.get_template("projects.html")
    projects = [
        DummyItem("PhD Topic 1", "projects/phd_active/topic1/"),
        DummyItem("PhD Topic 2", "projects/phd_available/topic2/"),
        DummyItem("UG Project 1", "projects/ug/project1/"),
        DummyItem("MSc Project 1", "projects/msc/project1/"),
    ]
    context = {
        "page": DummyPage(
            title="Projects",
            url="projects/",
            content="",
        ),
        "nav": DummyNav(projects),
    }
    output = template.render(context)
    assert "PhD Topic 1" in output
    assert "PhD Topic 2" in output
    assert "UG Project 1" in output
    assert "MSc Project 1" in output
    assert 'id="phd-assigned-projects"' in output
    assert 'id="phd-self-funded-available-projects"' in output
    assert 'id="msc-projects"' in output
    assert 'id="ug-projects"' in output


def test_render_team_partial(env):
    template = env.get_template("partials/render_team.html")
    render_fn = getattr(template.module, "render_team")

    members = [
        {
            "name": "Dr. Jane Doe",
            "role": "Principal Investigator",
            "bio": "Computer Vision & AI",
            "photo": "assets/team/jane.jpg",
            "url": "https://janedoe.example.edu",
            "social": [
                {
                    "title": "e-mail",
                    "link": "mailto:jane@example.edu",
                    "icon": "fontawesome/solid/envelope",
                },
                {
                    "title": "github",
                    "link": "https://github.com/janedoe",
                },
                {
                    "title": "scholar",
                    "link": "https://scholar.google.com/citations?user=123",
                },
            ],
        },
        {
            "name": "Alex Smith",
            "role": "PhD Candidate",
            "social": [
                {
                    "title": "linkedin",
                    "url": "https://linkedin.com/in/alexsmith",
                }
            ],
        },
    ]

    output = render_fn(members)
    assert 'class="team-grid"' in output
    assert 'class="team-avatar-wrapper"' in output
    assert 'src="assets/team/jane.jpg"' in output
    assert "alt=" not in output
    assert "Dr. Jane Doe" in output
    assert "Principal Investigator" in output
    assert "Computer Vision & AI" in output
    assert "https://janedoe.example.edu" in output
    assert "mailto:jane@example.edu" in output
    assert "https://github.com/janedoe" in output
    assert "https://scholar.google.com/citations?user=123" in output
    assert "Alex Smith" in output
    assert 'class="team-avatar-placeholder"' in output
    assert "https://linkedin.com/in/alexsmith" in output
    assert 'class="mock-icon"' in output


def test_render_team_partial_empty(env):
    template = env.get_template("partials/render_team.html")
    render_fn = getattr(template.module, "render_team")
    output = render_fn([])
    assert 'class="team-grid"' in output
    assert 'class="team-member"' not in output


def test_team_template_render_sections(env):
    template = env.get_template("team.html")
    meta = {
        "sections": [
            {
                "title": "Faculty",
                "description": "Principal investigators leading the lab.",
                "members": [
                    {
                        "name": "Dr. Jane Doe",
                        "role": "Lab Director",
                        "photo": "assets/team/jane.jpg",
                        "social": [
                            {
                                "title": "github",
                                "link": "https://github.com/janedoe",
                                "icon": "fontawesome/brands/github",
                            },
                            {
                                "title": "orcid",
                                "link": "https://orcid.org/0000-0000-0000-0000",
                            },
                        ],
                    }
                ],
            },
            {
                "title": "PhD Students",
                "members": [
                    {
                        "name": "Sam Patel",
                        "role": "PhD Researcher",
                        "photo": "https://example.com/sam.jpg",
                        "social": [
                            {
                                "title": "website",
                                "link": "https://sampatel.example.com",
                            }
                        ],
                    }
                ],
            },
        ]
    }
    context = {
        "page": DummyPage(
            url="team/",
            title="Lab Team",
            content='<p>Welcome to our research group.</p><div id="faculty"></div><div id="phd-students"></div>',
            meta=meta,
        ),
        "config": {"theme": {"features": []}},
    }
    output = template.render(context)
    assert "<h1>Lab Team</h1>" in output
    assert "Welcome to our research group." in output
    assert '<div id="faculty"></div>' not in output
    assert '<div id="phd-students"></div>' not in output
    assert '<h2 id="faculty">Faculty</h2>' in output
    assert '<h2 id="phd-students">PhD Students</h2>' in output
    assert "Principal investigators leading the lab." in output
    assert 'data-md-type="toc"' in output
    assert 'href="#faculty"' in output
    assert 'href="#phd-students"' in output
    assert "Dr. Jane Doe" in output
    assert "Sam Patel" in output
    assert "https://example.com/sam.jpg" in output
    assert "https://orcid.org/0000-0000-0000-0000" in output
    assert "https://sampatel.example.com" in output


def test_team_template_render_flat_members(env):
    template = env.get_template("team.html")
    meta = {
        "members": [
            {
                "name": "Dr. Ada Lovelace",
                "role": "Lead Scientist",
                "photo": "assets/team/ada.jpg",
                "social": [
                    {
                        "title": "github",
                        "link": "https://github.com/ada",
                    }
                ],
            }
        ]
    }
    context = {
        "page": DummyPage(url="team/", title="Team", content="", meta=meta),
        "config": {},
    }
    output = template.render(context)
    assert "<h1>Team</h1>" in output
    assert "Dr. Ada Lovelace" in output
    assert "Lead Scientist" in output
    assert "https://github.com/ada" in output
    assert 'data-md-type="toc"' not in output


def test_team_template_render_from_config(env):
    template = env.get_template("team.html")
    context = {
        "page": DummyPage(url="team/", title="Our Team", content="", meta={}),
        "config": {
            "extra": {
                "academic": {
                    "team": [
                        {
                            "title": "Core Members",
                            "members": [
                                {
                                    "name": "Alan Turing",
                                    "role": "Researcher",
                                    "photo": "assets/team/alan.jpg",
                                    "social": [
                                        {
                                            "title": "scholar",
                                            "link": "https://scholar.google.com/citations?user=turing",
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            }
        },
    }
    output = template.render(context)
    assert '<h2 id="core-members">Core Members</h2>' in output
    assert "Alan Turing" in output
    assert "https://scholar.google.com/citations?user=turing" in output
