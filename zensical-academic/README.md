# zensical-academic

Reusable page templates and theme components for academic and researcher CV websites using the [Zensical](https://zensical.org/) static site generator.

## Overview

`zensical-academic` provides structured, clean page templates and layout components for academic profiles:

- **About Page** (`about.html`): Profile hero with biographical summary, photo, social links, research interests, and applications.
- **Curriculum Vitae** (`cv.html`): Structured timeline entries for academic appointments, education, accomplishments, categorized certificates, and CV downloads.
- **Projects Showcase** (`projects.html`): Filterable card grid for PhD, MSc, and undergraduate projects.
- **Open Source Repositories** (`opensource.html`): Grid view for highlighted repositories with live GitHub stars and forks counters.
- **Lab Team** (`team.html`): Responsive grid of circular member avatar bubbles with names, roles, optional short bios, and social icon links below, supporting categorized sections with automatic TOC navigation or flat member lists.
- **Partials**: Reusable layout components (`partials/render_cards.html`, `partials/render_github_stars_forks.html`, `partials/render_team.html`).

## Usage

### Local Subfolder Plugin Mode

In your `zensical.toml`, configure the custom theme directory to point to this directory:

```toml
[project.theme]
name = "material"
custom_dir = "../zensical-academic/zensical_academic"
```

### Python Package Installation

Install via pip in editable mode or as a package:

```bash
pip install -e ./zensical-academic
```

And in `zensical.toml`:

```toml
[project.theme]
name = "academic"
```

## LaTeX CV Integration

`zensical-academic` compiles the LaTeX CV PDF directly from `zensical.toml` into `docs/assets/pdfs/cv.pdf`:

```bash
python -m zensical_academic cv.pdf
```

## Research Lab Team Page

Create a Markdown page (for example `docs/team.md`) using `template: team.html` with either grouped `sections` or a flat `members` list in frontmatter (or under `[project.extra.academic.team]` in `zensical.toml`):

```markdown
---
title: Team
template: team.html
sections:
  - title: Faculty
    members:
      - name: Dr. Jane Doe
        role: Principal Investigator
        photo: assets/team/jane.jpg
        url: https://janedoe.example.edu
        bio: Computer Vision & Multimedia
        social:
          - title: e-mail
            link: mailto:jane@example.edu
            icon: fontawesome/solid/envelope
          - title: github
            link: https://github.com/janedoe
          - title: scholar
            link: https://scholar.google.com/citations?user=EXAMPLE
          - title: orcid
            link: https://orcid.org/0000-0000-0000-0000
  - title: PhD Students
    members:
      - name: Alex Smith
        role: PhD Candidate
        photo: assets/team/alex.jpg
        social:
          - title: github
            link: https://github.com/alexsmith
          - title: linkedin
            link: https://linkedin.com/in/alexsmith
---

Meet the researchers and students of our lab.
```

When `icon` is omitted on a `social` entry, `team.html` automatically maps common titles (`email`, `github`, `scholar`, `linkedin`, `orcid`, `twitter`, `x`, `bluesky`, `website`) to bundled FontAwesome SVG icons.
