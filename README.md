# researcher-cv-website

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

This is the personal website of [Alan Guedes](https://github.com/alanlivio) hosted at [https://alanlivio.github.io](https://alanlivio.github.io). It is built using [Zensical](https://zensical.org/), the standalone [zensical-academic](https://github.com/alanlivio/zensical-academic) theme package ([PyPI](https://pypi.org/project/zensical-academic/)), and [moderncv-latex](https://github.com/moderncv/moderncv), with Markdown pages under `docs/`.

This is also a GitHub template useful to replicate ([click here](https://github.com/new?template_name=alanlivio.github.io)).

## Usage

Install dependencies (including `zensical-academic` from PyPI):

```bash
pip install -e ".[dev]"
```

The `zensical-academic` CLI creates `cv.pdf` using `moderncv` distributed with TeX Live; install it on Linux (`sudo apt-get install -y latexmk texlive-latex-extra texlive-fonts-extra texlive-luatex`) or Windows (`winget install MiKTeX`).

Build and validate the CV PDF and website with:

```bash
zensical-academic test
zensical-academic cv.pdf
zensical serve
```

The deploy to GitHub Pages is handled by [deploy.yml](.github/workflows/deploy.yml).
