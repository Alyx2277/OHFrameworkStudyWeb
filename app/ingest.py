"""Markdown 入库：扫描 content/public/intro → 解析 → 渲染 → 落库 → 归档标签。

一期不做文件监听，启动时与 POST /admin/api/ingest 各触发一次全量增量扫描。
"""

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

import frontmatter

from . import db, render
from .config import POSTS_DIR

HEADING_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)

UPSERT_SQL = """
INSERT INTO post (
    slug, title, summary, author, series, level, status, pub_date, updated_at,
    source_path, content_hash, raw_md, html, toc_json, body_plain, word_count
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(slug) DO UPDATE SET
    title = excluded.title,
    summary = excluded.summary,
    author = excluded.author,
    series = excluded.series,
    level = excluded.level,
    status = excluded.status,
    pub_date = excluded.pub_date,
    updated_at = excluded.updated_at,
    source_path = excluded.source_path,
    content_hash = excluded.content_hash,
    raw_md = excluded.raw_md,
    html = excluded.html,
    toc_json = excluded.toc_json,
    body_plain = excluded.body_plain,
    word_count = excluded.word_count
"""


def slug_from_path(rel: str) -> str:
    """posts/2026/03-arkts/index.md → 2026/03-arkts"""
    slug = rel[:-3] if rel.endswith(".md") else rel
    if slug.endswith("/index"):
        slug = slug[: -len("/index")]
    return slug


def normalize_tags(value) -> list[str]:
    """tags 支持 YAML 数组或逗号分隔字符串；去空、去重、限制长度。"""
    if not value:
        return []
    if isinstance(value, str):
        value = re.split(r"[,，]", value)
    tags = []
    for raw in value:
        name = re.sub(r"\s+", " ", str(raw).strip().lstrip("#")).replace("/", "-")
        if name and name not in tags:
            tags.append(name[:24])
    return tags[:8]


def _pub_date(value, path: Path) -> str:
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, str) and value.strip():
        return value.strip()[:10]
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d")


def _log(conn, rel: str, status: str, message: str | None = None, digest: str | None = None) -> None:
    conn.execute(
        "INSERT INTO ingest_log (source_path, status, message, content_hash, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (rel, status, message, digest, datetime.now().isoformat(timespec="seconds")),
    )


def sync_file(conn, path: Path, rel: str) -> str:
    raw = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    row = conn.execute(
        "SELECT content_hash, status FROM post WHERE source_path = ?", (rel,)
    ).fetchone()
    if row and row["content_hash"] == digest and row["status"] != "deleted":
        return "skipped"

    try:
        doc = frontmatter.loads(raw)
    except Exception as exc:  # YAML 写错只影响这一篇
        _log(conn, rel, "error", f"Front Matter 解析失败：{exc}", digest)
        return "error"

    meta = doc.metadata or {}
    body = doc.content
    slug = slug_from_path(rel)
    rendered = render.render(body, rel)
    tags = normalize_tags(meta.get("tags"))

    title = str(meta.get("title") or "").strip()
    if not title:
        found = HEADING_RE.search(body)
        title = found.group(1).strip() if found else slug

    summary = str(meta.get("summary") or "").strip() or rendered["plain"][:120]
    status = "draft" if str(meta.get("status", "published")).strip() == "draft" else "published"

    conn.execute(
        UPSERT_SQL,
        (
            slug,
            title,
            summary,
            str(meta.get("author") or "").strip(),
            str(meta.get("series") or "").strip() or None,
            str(meta.get("level") or "").strip() or None,
            status,
            _pub_date(meta.get("date"), path),
            datetime.now().isoformat(timespec="seconds"),
            rel,
            digest,
            raw,
            rendered["html"],
            json.dumps(rendered["toc"], ensure_ascii=False),
            rendered["plain"],
            rendered["word_count"],
        ),
    )
    post_id = conn.execute("SELECT id FROM post WHERE slug = ?", (slug,)).fetchone()["id"]

    conn.execute("DELETE FROM post_tag WHERE post_id = ?", (post_id,))
    for name in tags:
        conn.execute("INSERT OR IGNORE INTO tag (name) VALUES (?)", (name,))
        tag_id = conn.execute("SELECT id FROM tag WHERE name = ?", (name,)).fetchone()["id"]
        conn.execute("INSERT OR IGNORE INTO post_tag (post_id, tag_id) VALUES (?, ?)", (post_id, tag_id))

    _log(conn, rel, "ok", None, digest)
    return "ok"


def sync_all() -> dict:
    """扫描整个公开文章根目录（content/public/intro），返回各类处理条数。"""
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    counts = {"ok": 0, "skipped": 0, "error": 0, "deleted": 0}
    conn = db.connect()
    try:
        seen = []
        for path in sorted(POSTS_DIR.rglob("*.md")):
            rel = path.relative_to(POSTS_DIR).as_posix()
            if any(part.startswith((".", "_")) for part in Path(rel).parts):
                continue
            seen.append(rel)
            counts[sync_file(conn, path, rel)] += 1

        if seen:
            marks = ",".join("?" * len(seen))
            cursor = conn.execute(
                f"UPDATE post SET status = 'deleted' "
                f"WHERE status != 'deleted' AND source_path NOT IN ({marks})",
                seen,
            )
        else:
            cursor = conn.execute("UPDATE post SET status = 'deleted' WHERE status != 'deleted'")
        counts["deleted"] = cursor.rowcount

        conn.execute("DELETE FROM tag WHERE id NOT IN (SELECT tag_id FROM post_tag)")
        conn.commit()
    finally:
        conn.close()
    return counts
