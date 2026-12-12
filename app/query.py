"""只读查询：列表、详情、标签、搜索、人员。"""

import json

from .config import PAGE_SIZE


def _attach_tags(conn, posts: list[dict]) -> None:
    ids = [p["id"] for p in posts]
    grouped: dict[int, list[str]] = {}
    if ids:
        marks = ",".join("?" * len(ids))
        rows = conn.execute(
            f"SELECT pt.post_id, t.name FROM post_tag pt "
            f"JOIN tag t ON t.id = pt.tag_id "
            f"WHERE pt.post_id IN ({marks}) ORDER BY t.name",
            ids,
        ).fetchall()
        for row in rows:
            grouped.setdefault(row["post_id"], []).append(row["name"])
    for post in posts:
        post["tags"] = grouped.get(post["id"], [])


def list_posts(conn, page: int = 1, tag: str | None = None, q: str | None = None) -> dict:
    where = ["p.status = 'published'"]
    params: list = []

    if tag:
        where.append(
            "p.id IN (SELECT pt.post_id FROM post_tag pt "
            "JOIN tag t ON t.id = pt.tag_id WHERE t.name = ?)"
        )
        params.append(tag)
    if q:
        where.append("(p.title LIKE ? OR p.summary LIKE ? OR p.body_plain LIKE ?)")
        params.extend([f"%{q}%"] * 3)

    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) AS n FROM post p WHERE {clause}", params).fetchone()["n"]
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 1), pages)
    offset = (page - 1) * PAGE_SIZE

    rows = conn.execute(
        f"SELECT p.id, p.slug, p.title, p.summary, p.author, p.pub_date, p.word_count "
        f"FROM post p WHERE {clause} "
        f"ORDER BY p.pub_date DESC, p.id DESC LIMIT ? OFFSET ?",
        params + [PAGE_SIZE, offset],
    ).fetchall()
    posts = [dict(row) for row in rows]
    _attach_tags(conn, posts)
    return {"posts": posts, "total": total, "pages": pages, "page": page}


def get_post(conn, slug: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM post WHERE slug = ? AND status = 'published'", (slug,)
    ).fetchone()
    if not row:
        return None
    post = dict(row)
    post["toc"] = json.loads(post.pop("toc_json") or "[]")
    _attach_tags(conn, [post])
    return post


def list_tags(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT t.name, COUNT(*) AS count FROM tag t "
        "JOIN post_tag pt ON pt.tag_id = t.id "
        "JOIN post p ON p.id = pt.post_id AND p.status = 'published' "
        "GROUP BY t.name ORDER BY count DESC, t.name"
    ).fetchall()
    return [dict(row) for row in rows]


def list_people(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT id, name, role, expertise FROM person ORDER BY sort_order, id"
    ).fetchall()
    return [dict(row) for row in rows]


def stats(conn) -> dict:
    posts = conn.execute("SELECT COUNT(*) AS n FROM post WHERE status = 'published'").fetchone()["n"]
    tags = conn.execute(
        "SELECT COUNT(DISTINCT t.id) AS n FROM tag t "
        "JOIN post_tag pt ON pt.tag_id = t.id "
        "JOIN post p ON p.id = pt.post_id AND p.status = 'published'"
    ).fetchone()["n"]
    latest = conn.execute(
        "SELECT MAX(pub_date) AS d FROM post WHERE status = 'published'"
    ).fetchone()["d"]
    return {"posts": posts, "tags": tags, "latest": latest or ""}
