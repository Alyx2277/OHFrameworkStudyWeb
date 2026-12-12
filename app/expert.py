"""专精内容：直接读取 content/private/expert/ 下的板块目录，不经过数据库。

每个板块对应一个目录，目录内：
- index.md        板块总览（可选）
- *.md            板块笔记（可选）
- */index.md      目录形式的笔记，可带 assets/ 配图
"""

import re
from datetime import date, datetime
from pathlib import Path

import frontmatter

from . import render
from .config import EXPERT_DIR, EXPERT_TRACKS

HEADING_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)


def _info(slug: str) -> dict | None:
    return next((item for item in EXPERT_TRACKS if item["slug"] == slug), None)


def _pub_date(value, path: Path) -> str:
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, str) and value.strip():
        return value.strip()[:10]
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")


def _read(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    try:
        doc = frontmatter.loads(raw)
        meta = doc.metadata or {}
        body = doc.content
    except Exception:  # Front Matter 写坏时按纯正文渲染
        meta, body = {}, raw

    rel = path.relative_to(EXPERT_DIR).as_posix()
    rendered = render.render(
        body, rel, media_prefix="/media/expert", link_prefix="/expert"
    )
    title = str(meta.get("title") or "").strip()
    if not title:
        found = HEADING_RE.search(body)
        fallback = path.parent.name if path.name == "index.md" else path.stem
        title = found.group(1).strip() if found else fallback

    return {
        "title": title,
        "summary": str(meta.get("summary") or "").strip() or rendered["plain"][:120],
        "date": _pub_date(meta.get("date"), path),
        "html": rendered["html"],
        "toc": rendered["toc"],
        "word_count": rendered["word_count"],
    }


def _article_paths(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    paths = []
    for entry in sorted(folder.iterdir()):
        if entry.name.startswith((".", "_")):
            continue
        if entry.is_file() and entry.suffix == ".md" and entry.name != "index.md":
            paths.append(entry)
        elif entry.is_dir() and (entry / "index.md").is_file():
            paths.append(entry / "index.md")
    return paths


def _article_slug(folder: Path, path: Path) -> str:
    slug = path.relative_to(folder).as_posix()[:-3]
    return slug[: -len("/index")] if slug.endswith("/index") else slug


def get_track(slug: str) -> dict | None:
    info = _info(slug)
    if info is None:
        return None
    folder = EXPERT_DIR / slug
    index_path = folder / "index.md"
    overview = _read(index_path) if index_path.is_file() else None

    articles = []
    for path in _article_paths(folder):
        item = _read(path)
        item["slug"] = _article_slug(folder, path)
        articles.append(item)
    articles.sort(key=lambda item: (item["date"], item["slug"]), reverse=True)
    return {**info, "overview": overview, "articles": articles}


def get_article(track_slug: str, slug: str) -> dict | None:
    info = _info(track_slug)
    if info is None:
        return None
    folder = EXPERT_DIR / track_slug
    for path in _article_paths(folder):
        if _article_slug(folder, path) == slug:
            item = _read(path)
            item["slug"] = slug
            item["track"] = info
            return item
    return None
