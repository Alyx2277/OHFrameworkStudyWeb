"""FastAPI 应用装配：只读页面 + 手动触发入库。

启动：python -m uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, ingest, query
from .config import PAGE_SIZE, POSTS_DIR, WEB_DIR

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# 尚未接入后端的占位页，直接透传静态文件。
LEGACY_PAGES = {"repo", "products", "framework", "kernel"}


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


@app.get("/{name}.html")
def legacy_page(name: str):
    if name not in LEGACY_PAGES:
        raise HTTPException(status_code=404, detail="页面不存在")
    return FileResponse(WEB_DIR / f"{name}.html")
