"""Zensical Academic Theme and Page Templates."""

from __future__ import annotations

from datetime import date, datetime
import os
from pathlib import Path
import re
from typing import Any

import yaml
from markdown import Extension, Markdown
from markdown.postprocessors import Postprocessor
from markdown.preprocessors import Preprocessor

__version__ = "0.1.0"
__all__ = ["AcademicExtension", "__version__", "makeExtension"]

_NEWS_MARKER = "<!-- NEWS_LIST -->"


def _parse_post_date(raw_date: Any) -> date | None:
    if isinstance(raw_date, dict):
        raw_date = raw_date.get("created")
    if isinstance(raw_date, datetime):
        return raw_date.date()
    if isinstance(raw_date, date):
        return raw_date
    if isinstance(raw_date, str):
        text = raw_date.strip()
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                return datetime.strptime(text[:10], fmt).date()
            except ValueError:
                continue
    return None


def _read_blog_post(post_path: Path) -> dict[str, Any] | None:
    text = post_path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            parsed = yaml.safe_load(parts[1])
            if isinstance(parsed, dict):
                meta = parsed
            body = parts[2]
    if meta.get("draft"):
        return None
    post_date = _parse_post_date(meta.get("date"))
    if post_date is None:
        return None
    title = meta.get("title")
    if not title:
        match = re.search(r"^\s*#\s+(.+?)\s*$", body, re.MULTILINE)
        title = match.group(1).strip() if match else post_path.stem
    return {
        "date": post_date,
        "pin": bool(meta.get("pin", False)),
        "title": str(title),
        "path": post_path,
    }


def _resolve_blog_dir(meta: dict[str, Any], config: Any, docs_dir: Path) -> str:
    news_cfg = meta.get("news")
    if isinstance(news_cfg, dict) and news_cfg.get("dir"):
        return str(news_cfg["dir"])
    if meta.get("news_dir"):
        return str(meta["news_dir"])
    if isinstance(config, dict):
        plugins = config.get("plugins")
        if isinstance(plugins, dict):
            blogs = plugins.get("blogs")
            if isinstance(blogs, list) and blogs:
                blog_cfg = blogs[0].get("config") if isinstance(blogs[0], dict) else None
                if isinstance(blog_cfg, dict) and blog_cfg.get("blog_dir"):
                    return str(blog_cfg["blog_dir"])
            blog_entry = plugins.get("blog")
            if isinstance(blog_entry, dict) and blog_entry.get("blog_dir"):
                return str(blog_entry["blog_dir"])
    if (docs_dir / "news" / "posts").is_dir():
        return "news"
    return "blog"


class AcademicNewsPreprocessor(Preprocessor):
    def run(self, lines: list[str]) -> list[str]:
        has_marker = any(line.strip() == _NEWS_MARKER for line in lines)
        context = None
        for processor in self.md.preprocessors:
            if getattr(processor, "name", None) == "rendering_context":
                context = processor
                break
        meta: dict[str, Any] = {}
        config: Any = None
        page_path = ""
        if context is not None:
            page = getattr(context, "page", None)
            if page is not None:
                raw_meta = getattr(page, "meta", None)
                if isinstance(raw_meta, dict):
                    meta = raw_meta
                page_path = getattr(page, "path", "") or ""
            config = getattr(context, "config", None)

        news_cfg = meta.get("news")
        news_enabled = (
            has_marker
            or bool(news_cfg)
            or bool(meta.get("news_dir"))
            or meta.get("news_limit") is not None
        )
        if not news_enabled or news_cfg is False:
            return lines

        docs_dir_val = config.get("docs_dir") if isinstance(config, dict) else None
        docs_dir = Path(docs_dir_val) if docs_dir_val else (Path.cwd() / "docs")
        blog_dir = _resolve_blog_dir(meta, config, docs_dir)
        posts_dir = docs_dir / blog_dir / "posts"

        limit = None
        if isinstance(news_cfg, dict) and news_cfg.get("limit") is not None:
            limit = int(news_cfg["limit"])
        elif meta.get("news_limit") is not None:
            limit = int(meta["news_limit"])

        news_title = "News"
        if isinstance(news_cfg, dict) and news_cfg.get("title"):
            news_title = str(news_cfg["title"])

        posts: list[dict[str, Any]] = []
        if posts_dir.is_dir():
            for post_file in sorted(posts_dir.rglob("*.md")):
                item = _read_blog_post(post_file)
                if item is not None:
                    posts.append(item)

        posts.sort(
            key=lambda item: (item["pin"], item["date"], item["title"].lower()),
            reverse=True,
        )
        if limit is not None and limit >= 0:
            posts = posts[:limit]

        base_dir = (docs_dir / page_path).parent if page_path else docs_dir
        rendered_items: list[str] = []
        for item in posts:
            rel_path = Path(os.path.relpath(item["path"], base_dir)).as_posix()
            date_label = item["date"].strftime("%b %Y")
            rendered_items.append(f"- **{date_label}** [{item['title']}]({rel_path})")

        if has_marker:
            output: list[str] = []
            for line in lines:
                if line.strip() == _NEWS_MARKER:
                    output.extend(rendered_items)
                else:
                    output.append(line)
            return output

        index_file = docs_dir / blog_dir / "index.md"
        footer_lines: list[str] = []
        if index_file.is_file():
            rel_index = Path(os.path.relpath(index_file, base_dir)).as_posix()
            if not any(rel_index in line for line in lines):
                footer_lines = ["", f"See all [{news_title}]({rel_index})."]

        heading_pattern = re.compile(
            rf"^\s*##\s+{re.escape(news_title)}\s*$", re.IGNORECASE
        )
        for idx, line in enumerate(lines):
            if heading_pattern.match(line):
                return (
                    lines[: idx + 1]
                    + [""]
                    + rendered_items
                    + footer_lines
                    + [""]
                    + lines[idx + 1 :]
                )

        if not rendered_items:
            return lines

        result = list(lines)
        if result and result[-1].strip():
            result.append("")
        result.append(f"## {news_title}")
        result.append("")
        result.extend(rendered_items)
        result.extend(footer_lines)
        return result


class AcademicSectionsPostprocessor(Postprocessor):
    def run(self, text: str) -> str:
        context = None
        for processor in self.md.preprocessors:
            if getattr(processor, "name", None) == "rendering_context":
                context = processor
                break
        if context is None or not hasattr(context, "page"):
            return text
        meta = getattr(context.page, "meta", None)
        if not isinstance(meta, dict):
            return text
        sections = meta.get("sections")
        if not isinstance(sections, list):
            return text
        anchors: list[str] = []
        for sec in sections:
            if not isinstance(sec, dict):
                continue
            sec_id = sec.get("id")
            if not sec_id and sec.get("title"):
                sec_id = str(sec["title"]).lower().replace(" ", "-")
            if sec_id and f'id="{sec_id}"' not in text:
                anchors.append(f'<div id="{sec_id}"></div>')
        if not anchors:
            return text
        return text + "\n" + "\n".join(anchors)


class AcademicExtension(Extension):
    def extendMarkdown(self, md: Markdown) -> None:
        md.preprocessors.register(
            AcademicNewsPreprocessor(md),
            "zensical_academic_news",
            25,
        )
        md.postprocessors.register(
            AcademicSectionsPostprocessor(md),
            "zensical_academic_sections",
            0,
        )


def makeExtension(**kwargs: Any) -> AcademicExtension:
    return AcademicExtension(**kwargs)


def _register_zensical_hook() -> None:
    try:
        import zensical.config as zc
    except ImportError:
        return
    if getattr(zc, "_academic_hooked", False):
        return
    orig_apply_defaults = zc._apply_defaults

    def _apply_defaults_with_theme_extensions(
        config: dict[str, Any], path: str
    ) -> dict[str, Any]:
        theme_cfg_path = Path(__file__).resolve().parent / "mkdocs_theme.yml"
        if theme_cfg_path.is_file():
            with theme_cfg_path.open(encoding="utf-8") as f:
                theme_data = yaml.safe_load(f) or {}
            theme_font = theme_data.get("font")
            if isinstance(theme_font, dict):
                theme_section = config.get("theme")
                if isinstance(theme_section, dict) and "font" not in theme_section:
                    theme_section["font"] = dict(theme_font)
            theme_exts = theme_data.get("markdown_extensions")
            if isinstance(theme_exts, dict):
                user_exts = config.get("markdown_extensions")
                if user_exts is None:
                    merged = dict(theme_exts)
                elif isinstance(user_exts, dict):
                    merged = {**theme_exts, **user_exts}
                elif isinstance(user_exts, list):
                    merged = list(user_exts) + [
                        {k: v} if v else k for k, v in theme_exts.items()
                    ]
                else:
                    merged = user_exts
                config["markdown_extensions"] = merged
        result = orig_apply_defaults(config, path)
        if isinstance(result.get("theme"), dict):
            result["theme"].pop("markdown_extensions", None)
        return result

    zc._apply_defaults = _apply_defaults_with_theme_extensions
    zc._academic_hooked = True


_register_zensical_hook()
