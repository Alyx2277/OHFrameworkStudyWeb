"""FastAPI 应用装配：只读页面 + 手动触发入库。

启动：python -m uvicorn app.main:app --reload
"""

import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from . import db, expert, ingest, query
from . import render as markdown_render
from .config import CONTENT_DIR, EXPERT_DIR, EXPERT_TRACKS, PAGE_SIZE, POSTS_DIR, REPO_DOC, WEB_DIR

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# 尚未接入后端的占位页，直接透传静态文件。
LEGACY_PAGES = {"products"}
EXPERT_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}


class PersonPayload(BaseModel):
    id: int | None = None
    name: str
    role: str = ""
    expertise: str = ""


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    print("[ingest]", ingest.sync_all())
    yield


app = FastAPI(title="入坑开源鸿蒙", lifespan=lifespan)

POSTS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/assets", StaticFiles(directory=WEB_DIR / "assets"), name="assets")
app.mount("/media/posts", StaticFiles(directory=POSTS_DIR), name="media")


def get_db():
    conn = db.connect()
    try:
        yield conn
    finally:
        conn.close()


def render(request: Request, name: str, **context):
    return templates.TemplateResponse(request, name, context)


def pager(request: Request, page: int, pages: int) -> dict:
    return {
        "prev_url": str(request.url.include_query_params(page=page - 1)) if page > 1 else None,
        "next_url": str(request.url.include_query_params(page=page + 1)) if page < pages else None,
    }


@app.get("/")
def index(request: Request, page: int = 1, conn=Depends(get_db)):
    data = query.list_posts(conn, page=page)
    return render(
        request, "index.html",
        active="notes",
        tags=query.list_tags(conn),
        stats=query.stats(conn),
        start_index=(data["page"] - 1) * PAGE_SIZE,
        **data,
        **pager(request, data["page"], data["pages"]),
    )


@app.get("/post/{slug:path}")
def post_detail(request: Request, slug: str, conn=Depends(get_db)):
    post = query.get_post(conn, slug)
    if not post:
        raise HTTPException(status_code=404, detail="文章不存在")
    return render(request, "post.html", active="notes", post=post)


@app.get("/tag/{name}")
def tag_page(request: Request, name: str, page: int = 1, conn=Depends(get_db)):
    data = query.list_posts(conn, page=page, tag=name)
    return render(
        request, "list.html",
        active="notes",
        heading=f"标签：{name}",
        note="同一标签下的全部笔记。",
        start_index=(data["page"] - 1) * PAGE_SIZE,
        **data,
        **pager(request, data["page"], data["pages"]),
    )


@app.get("/search")
def search_page(request: Request, q: str = "", page: int = 1, conn=Depends(get_db)):
    q = q.strip()
    data = query.list_posts(conn, page=page, q=q or None)
    return render(
        request, "list.html",
        active="notes",
        heading=f"搜索：{q}" if q else "搜索",
        note="标题、摘要与正文的模糊匹配（一期用 LIKE，后续换 FTS5 trigram）。",
        start_index=(data["page"] - 1) * PAGE_SIZE,
        **data,
        **pager(request, data["page"], data["pages"]),
    )


@app.get("/people")
def people_page(request: Request, conn=Depends(get_db)):
    return render(
        request, "people.html",
        active="people",
        members=query.list_people(conn),
        stats=query.stats(conn),
    )


@app.post("/admin/api/people")
def save_person(payload: PersonPayload, conn=Depends(get_db)):
    """前端编辑窗口使用：有 id 则更新，无 id 则新增。"""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="姓名不能为空")
    role = payload.role.strip()
    expertise = payload.expertise.strip()
    try:
        if payload.id is None:
            order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), 0) + 1 FROM person"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO person (name, role, expertise, sort_order) VALUES (?, ?, ?, ?)",
                (name, role, expertise, order),
            )
        else:
            cursor = conn.execute(
                "UPDATE person SET name = ?, role = ?, expertise = ? WHERE id = ?",
                (name, role, expertise, payload.id),
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="成员不存在")
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=409, detail="姓名已存在")
    return {"ok": True}


@app.delete("/admin/api/people/{person_id}")
def remove_person(person_id: int, conn=Depends(get_db)):
    cursor = conn.execute("DELETE FROM person WHERE id = ?", (person_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="成员不存在")
    return {"ok": True}


@app.get("/repo")
def repo_page(request: Request):
    """代码仓页：直接渲染 content/private/repo/代码仓.md，不经过数据库。"""
    if not REPO_DOC.is_file():
        raise HTTPException(status_code=404, detail="代码仓文档不存在")
    doc = markdown_render.render(
        REPO_DOC.read_text(encoding="utf-8"),
        REPO_DOC.relative_to(CONTENT_DIR).as_posix(),
        toc_depth="1-2",
    )
    updated = datetime.fromtimestamp(REPO_DOC.stat().st_mtime).strftime("%Y-%m-%d")
    return render(request, "repo.html", active="repo", doc=doc, updated=updated)


@app.get("/expert")
def expert_page(request: Request, track: str = "framework"):
    """专精页：单页切换各板块，内容来自 content/private/expert/{板块}/。"""
    current = expert.get_track(track)
    if current is None:
        raise HTTPException(status_code=404, detail="专精板块不存在")
    return render(
        request, "expert.html",
        active="expert",
        tracks=EXPERT_TRACKS,
        track=current,
    )


@app.get("/expert/{track}/{slug:path}")
def expert_article(request: Request, track: str, slug: str):
    post = expert.get_article(track, slug)
    if not post:
        raise HTTPException(status_code=404, detail="专精文章不存在")
    return render(request, "expert_post.html", active="expert", post=post)


@app.get("/media/expert/{path:path}")
def expert_media(path: str):
    """只放行专精目录下的图片，避免直接下载 Markdown 源文件。"""
    root = EXPERT_DIR.resolve()
    target = (root / path).resolve()
    if (
        root not in target.parents
        or not target.is_file()
        or target.suffix.lower() not in EXPERT_IMAGE_SUFFIXES
    ):
        raise HTTPException(status_code=404, detail="资源不存在")
    return FileResponse(target)


@app.get("/healthz")
def healthz(conn=Depends(get_db)):
    return {"status": "ok", "posts": query.stats(conn)["posts"]}


@app.post("/admin/api/ingest")
def trigger_ingest():
    """手工投放文章后调用一次即可入库；未做热加载。"""
    return ingest.sync_all()


@app.get("/index.html")
def legacy_index():
    return RedirectResponse("/")


@app.get("/people.html")
def legacy_people():
    return RedirectResponse("/people")


@app.get("/repo.html")
def legacy_repo():
    return RedirectResponse("/repo")


@app.get("/framework.html")
def legacy_framework():
    return RedirectResponse("/expert?track=framework")


@app.get("/kernel.html")
def legacy_kernel():
    return RedirectResponse("/expert?track=kernel")


@app.get("/{name}.html")
def legacy_page(name: str):
    if name not in LEGACY_PAGES:
        raise HTTPException(status_code=404, detail="页面不存在")
    return FileResponse(WEB_DIR / f"{name}.html")
