# 入坑开源鸿蒙（FallinOpenHarmony）· 一期设计文档

| 项目 | 内容 |
| --- | --- |
| 项目名称 | 入坑开源鸿蒙（FallinOpenHarmony） |
| 项目代号 | OHWeb（OHTeachingWeb） |
| 文档版本 | v1.0（一期方案） |
| 定位 | 开源 OpenHarmony 学习资料站点（一期部署于内网） |
| 部署环境 | 公司内网，单机 |
| 技术栈 | Python 3.11+ / FastAPI / SQLite / Jinja2 / 原生 CSS |

---

## 1. 背景与目标

团队在学习 OpenHarmony 框架开发过程中，会持续产出 Markdown 形式的学习笔记、源码分析、踩坑记录。这些内容目前散落在各人的本地目录或聊天记录里，缺少统一的沉淀与检索入口。

本项目要解决的核心问题只有一个：**让 Markdown 文章能被低成本、持续地发布出来，并且能被快速找到。**

### 1.1 设计原则

1. **内容与程序分离**：文章是数据，不是代码。增删改文章不该触碰应用代码，也不该重启服务。
2. **单一入库通道**：无论内容来自网页上传、手工投放还是接口推送，都走同一套解析/校验/索引流水线，避免出现"两套逻辑两种结果"。
3. **够用即可**：单机、单进程、SQLite。不引入 Redis / Elasticsearch / 消息队列 / 前后端分离构建链。
4. **可迁移**：数据落在标准文件（Markdown + SQLite）里，二期换数据库或加服务不影响内容资产。
5. **离线可用**：所有前端静态资源（代码高亮、图表、公式）本地化，不依赖任何公网 CDN。

### 1.2 非目标（一期明确不做）

- 用户注册、登录、个人空间、点赞、评论
- 在线富文本编辑器、协同编辑、草稿审批流
- 多语言、SEO、无障碍专项优化
- 高可用、集群、读写分离
- 全文检索的语义搜索 / 向量检索

---

## 2. 需求拆解

### 2.1 功能需求

| 编号 | 需求 | 说明 | 优先级 |
| --- | --- | --- | --- |
| F1 | 文章列表 | 按发布时间倒序，分页，显示标题/摘要/作者/标签/时间 | P0 |
| F2 | 文章详情 | Markdown 渲染为 HTML，支持代码高亮、表格、目录、图片 | P0 |
| F3 | 网页端写作 | 后台新建/编辑文章：标题、标签、摘要、正文、发布/草稿，保存即发布 | P0 |
| F4 | 元信息解析 | 表单生成 Front Matter；整篇 `.md` 上传时从 Front Matter 解析 | P0 |
| F5 | 全文搜索 | 中文可搜，标题/正文/标签均可命中 | P0 |
| F6 | 标签/分类浏览 | 按标签聚合文章 | P1 |
| F7 | 内容管理后台 | 文章列表、删除、重建索引、入库日志 | P1 |
| F8 | 文章目录（TOC） | 详情页右侧锚点导航 | P1 |
| F9 | 站内相对链接/图片 | `./assets/a.png`、`[x](./other.md)` 能正确解析 | P1 |
| F10 | 编辑器实时预览 | 复用服务端渲染，预览即最终效果 | P1 |
| F11 | 正文插图 | 逐张上传图片，自动落到该文 `assets/` 并插入 URL | P1 |
| F12 | 阅读计数 | 简单浏览量统计（可选，用于排序参考） | P2 |

### 2.2 非功能需求

| 维度 | 指标 |
| --- | --- |
| 数据规模 | 一期 ≤ 2000 篇，单篇 ≤ 200KB，总内容 ≤ 500MB（含图片） |
| 并发 | 同时在线 ≤ 100，峰值 QPS ≤ 30 |
| 响应 | 列表/详情页 P95 < 300ms；搜索 P95 < 200ms（内网） |
| 时效 | 文章变更后 ≤ 10s 可在站内看到 |
| 可用性 | 单机，允许维护窗口重启；数据每日备份 |
| 浏览器 | Chrome / Edge 最近两个大版本，兼容 1366×768 及以上分辨率 |
| 安全 | 仅内网访问；管理入口需认证；Markdown 中的原始 HTML 需白名单过滤 |

---

## 3. 总体架构

```
                    ┌─────────────────── 内网用户（浏览器）───────────────────┐
                    │                                                        │
                    ▼                                                        │
        ┌───────────────────────┐                              只读访问      │
        │   Nginx (80)          │───────────────────────────────────────────┘
        │   · 静态资源 /static  │
        │   · /admin Basic Auth │
        └──────────┬────────────┘
                   │ proxy_pass 127.0.0.1:8000
                   ▼
        ┌────────────────────────────────────────────────────┐
        │  FastAPI 应用（单进程，Uvicorn）                    │
        │                                                    │
        │  只读路由           管理路由            健康检查     │
        │  /  /post/{slug}    /admin/*            /healthz    │
        │  /tag/{tag}  /search                               │
        │        │                  │                        │
        │        └──────┬───────────┘                        │
        │               ▼                                    │
        │      ┌─────────────────┐    ┌──────────────────┐  │
        │      │ 查询服务(query)  │    │ 入库服务(ingest) │  │
        │      └────────┬────────┘    └────────┬─────────┘  │
        └───────────────┼──────────────────────┼────────────┘
                        │                      │
                        ▼                      ▼
                ┌──────────────────────────────────────┐
                │  SQLite（WAL）                       │
                │  post / tag / post_fts / ingest_log  │
                └──────────────────────────────────────┘
                                          ▲
                        ┌─────────────────┴──────────────────┐
                        │  内容入口（全部收敛到同一流水线）   │
                        │  ① 网页编辑器/上传（唯一主通道）    │
                        │  ② 手工投放 .md 到 content/（批量） │
                        │  ③ POST /admin/api/posts（脚本）    │
                        └────────────────────────────────────┘
```

### 3.1 关键决策：为什么是"文件为源、SQLite 为索引"

- **Markdown 文件是唯一事实来源（Source of Truth）**，数据库只是索引与渲染缓存。数据库损坏时，删库重扫即可恢复，成本近乎为零。
- 这样网页上传、手工投放、接口推送三种入口天然统一：都先落成磁盘上的 `.md` 文件，再触发索引。
- 对比"直接写数据库"：好处是内容可整目录打包迁移、可离线备份、可被其他工具直接消费。

### 3.2 渲染位置：服务端渲染，不使用 SPA

- 一期无复杂交互，Jinja2 服务端模板 + 少量原生 JS 足够。
- 优点：无 Node 构建链、首页可缓存、内网弱机型首屏快、部署只需一个 Python 进程。
- Markdown 在**入库时**渲染成 HTML 并存入 `post.html` 字段，读路径不重复渲染（详见 6.3）。

---

## 4. 技术选型

| 层 | 选型 | 理由 |
| --- | --- | --- |
| Web 框架 | FastAPI | 自带 ASGI、依赖注入、自动 API 文档，代码量小 |
| WSGI/ASGI 服务 | Uvicorn（单 worker） | 规模小，单进程即可；多 worker 会增加 SQLite 写竞争 |
| 模板 | Jinja2 | 与 FastAPI/Starlette 官方集成，语法简单 |
| Markdown | `markdown` + `pymdown-extensions` | 生态成熟，`toc`/`codehilite`/`admonition` 开箱可用 |
| Front Matter | `python-frontmatter` | YAML 头解析，一行搞定 |
| HTML 清洗 | `nh3` | Rust 实现，快，白名单模型清晰（`bleach` 的替代） |
| 代码高亮 | Pygments（服务端生成） + 本地 CSS | 不在浏览器跑 JS 高亮，首屏稳定 |
| 图表 | Mermaid（本地 `mermaid.min.js`，按需加载） | 学习笔记常画时序/架构图 |
| 公式 | KaTeX（本地资源，一期可选） | 算法/图形学笔记可能涉及 |
| 数据库 | SQLite 3（WAL 模式，FTS5） | 零运维，单文件备份，`trigram` 分词支持中文子串检索 |
| 文件监听 | `watchdog`（inotify/ReadDirectoryChangesW） + 周期兜底扫描 | 容器与网络盘事件不可靠，必须有轮询兜底 |
| 认证 | Nginx `auth_basic`（一期） | 零代码，团队场景足够；应用层保留 `ADMIN_TOKEN` 可选校验 |
| 部署 | systemd + venv（推荐）/ Docker（可选） | 内网单机，不引入 K8s/Compose 编排复杂度 |
| 日志 | 标准 `logging` 输出到 journald 或文件 | 不引入 ELK |

> **依赖清单（requirements.txt 预期）**：fastapi、uvicorn[standard]、jinja2、python-multipart、markdown、pymdown-extensions、pygments、python-frontmatter、nh3、watchdog、pyyaml。

---

## 5. 内容规范

### 5.1 目录结构

```
content/                          # 内容根目录（应用写入，可整目录打包迁移/备份）
├── _meta/
│   └── site.yaml                 # 站点名称、公告、导航配置
├── posts/
│   ├── 2026/
│   │   └── 03-oh-arkts-basics/
│   │       ├── index.md          # 目录形式：适合带图片/附件的长文
│   │       └── assets/
│   │           └── lifecycle.png
│   │   └── 04-ipc-overview.md    # 单文件形式：短笔记
│   └── drafts/                   # status=draft，不对外展示
├── pages/
│   └── about.md                  # 独立页面（关于、学习路线）
└── assets/                       # 全局共享图片
```

规则：

- 文章的 **slug 由相对路径推导**：`posts/2026/03-oh-arkts-basics/index.md` → `2026/03-oh-arkts-basics`；`posts/2026/04-ipc-overview.md` → `2026/04-ipc-overview`。不做拼音转换，避免重名与中文拼音歧义。
- 目录形式的文章，其 `assets/` 内的图片通过相对路径引用，入库时重写为 `/media/{slug}/xxx.png`。
- `drafts/` 下的文章只在后台可见。
- **网页端新建文章时路径自动生成**：`posts/{年}/{月}-{slug}/index.md`，`slug` 由标题转写（保留中英文、数字、连字符，去空格与符号），同日重名追加 `-2`、`-3`。作者无需关心目录结构。

### 5.2 Front Matter 规范

网页端填写的是表单字段，服务端生成下列 Front Matter；直接上传的 `.md` 也按同一格式解析，两条路产物完全一致。

```markdown
---
title: ArkTS 状态管理原理速览
date: 2026-03-12
author: 张三
tags: [ArkTS, 状态管理, 源码分析]
summary: 从 @State 到 ObservedProperty 的调用链，10 分钟看懂状态刷新。
status: published          # published | draft
series: OpenHarmony 入门   # 可选，系列名
level: beginner            # 可选：beginner | intermediate | advanced
---

正文从这里开始……
```

| 字段 | 必填 | 缺省行为 |
| --- | --- | --- |
| `title` | 是（后台表单强校验） | 整篇上传缺失时用一级标题，再缺失则用 slug |
| `date` | 否 | 取文件 mtime |
| `author` | 否 | 站点默认作者 |
| `tags` | 否 | 为空数组 |
| `summary` | 否 | 取正文前 120 字纯文本 |
| `status` | 否 | `published` |
| `series` / `level` | 否 | 空 |

### 5.3 Markdown 支持范围

- 常用语法：标题、列表、表格、引用、脚注、任务列表、删除线、图片、链接。
- 围栏代码块 + 语言标识（高亮）；` ```mermaid ` 渲染为图。
- 提示块：`!!! note / warning / tip`（`admonition` 扩展）。
- 行内 HTML：**允许但需白名单过滤**（保留 `kbd`、`details`、`sup` 等，剔除 `script`/`iframe`/`style`/事件属性）。
- 站内链接：`[另一篇](./04-ipc-overview.md)` 自动改写为 `/post/2026/04-ipc-overview`。

---

## 6. 核心模块设计

### 6.1 模块划分

```
app/
├── main.py            # 应用装配：路由、模板、静态目录、启动钩子
├── config.py          # 环境变量读取（pydantic-settings 或 dataclass）
├── db.py              # 连接管理（WAL）、建表、事务封装
├── models.py          # 数据结构（PostMeta / PostRecord）
├── services/
│   ├── ingest.py      # 解析 → 渲染 → 清洗 → 落库 → 建索引（核心）
│   ├── render.py      # Markdown → HTML / TOC / 纯文本 / 链接重写
│   ├── query.py       # 列表、详情、标签、搜索
│   ├── media.py       # 图片落盘与路径校验（唯一写图片的入口）
│   └── watcher.py     # 文件监听 + 周期兜底扫描（后台线程）
├── routers/
│   ├── public.py      # 首页、详情、标签、搜索、页面
│   └── admin.py       # 编辑器、保存、插图、删除、重建索引、文章列表
└── templates/
    ├── base.html
    ├── index.html
    ├── post.html
    ├── tag.html
    ├── search.html
    ├── admin.html
    └── editor.html
```

设计约束：`routers` 只做参数校验与模板渲染，业务逻辑全部在 `services`；`render.py` 不访问数据库，`ingest.py` 不拼 HTML 字符串。这样二期替换渲染器或加接口不影响其他部分。

### 6.2 入库流水线（核心）

```
 入口A: 网页编辑器/上传（主）      入口B: 目录扫描/文件事件    入口C: 接口推送
        │                              │                        │
        └──────────────┬───────────────┴────────────────────────┘
                       ▼
          ① 读取字节 → SHA-256 内容指纹
                       ▼
          ② 若与库中 content_hash 相同 → 跳过（幂等）
                       ▼
          ③ 解析 Front Matter（失败 → 记 ingest_log(status=error)，不影响其他文章）
                       ▼
          ④ 校验：slug 合法性、大小上限、必填字段、图片体积
                       ▼
          ⑤ 渲染：Markdown → HTML / TOC / 纯文本；重写相对链接与图片
                       ▼
          ⑥ 清洗：nh3 白名单过滤
                       ▼
          ⑦ 单事务写入：upsert post → 重建该行 FTS → 更新 tag → 写 ingest_log
                       ▼
          ⑧ 失效缓存（列表页片段缓存 / 首页统计）
```

要点：

- **幂等**：以 `content_hash` 判断是否需要处理。重复扫描、接口重推、上传同名文件都不会产生脏数据。
- **单篇失败隔离**：一篇 Front Matter 写错只写一条错误日志，首页顶部提示"有 N 篇文章入库失败"，不阻塞整批。
- **删除同步**：`--prune` 语义——扫描时记录本轮见过的 `source_path`，未出现的标记 `deleted`。默认不物理删除，保留可回溯；后台提供"清理已删除"按钮。
- **写串行化**：所有写入经同一个 `threading.Lock` + 单连接写入（SQLite WAL 下读不阻塞写）。规模小，无需连接池。

伪代码：

```python
def sync_file(path: Path) -> SyncResult:
    raw = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    rel = path.relative_to(settings.content_dir).as_posix()
    slug = slug_from_path(rel)

    if (old := repo.get_by_path(rel)) and old.content_hash == digest:
        return SyncResult(skipped=True)

    doc = frontmatter.loads(raw)           # YAMLError -> 记录错误并返回
    meta = build_meta(doc, rel, slug)      # 补默认值、校验长度与 slug
    html = render_markdown(doc.content, slug=slug, base_dir=path.parent)
    html = sanitize(html)
    plain = html_to_text(html)

    with write_lock, db.tx():
        post_id = repo.upsert(meta, raw=raw, digest=digest, html=html, plain=plain)
        repo.replace_fts(post_id, meta.title, meta.summary, plain, meta.tags)
        repo.replace_tags(post_id, meta.tags)
        repo.log(rel, "ok", digest)
    invalidate_cache()
    return SyncResult(changed=True)
```

### 6.3 渲染细节

```python
MD_EXTENSIONS = [
    "extra",            # 表格、围栏代码、脚注、属性列表等
    "sane_lists",
    "toc",              # 生成锚点，用于侧边目录
    "admonition",
    "pymdownx.superfences",
    "pymdownx.highlight",   # 内部使用 Pygments
    "pymdownx.tasklist",
]
```

- **TOC**：`markdown` 的 `toc` 扩展输出 `toc_tokens`，序列化为 JSON 存 `post.toc_json`，详情页直接渲染成侧栏，无需二次解析。
- **锚点**：标题 id 由扩展生成；中文标题的 slug 交给扩展处理，若出现空 id 则回退为 `h-{序号}`。
- **相对链接重写**：`resolve_links(html, current_slug)` 将 `./x.md`、`../y/index.md` 统一改写为 `/post/{slug}`；图片 `./assets/a.png` 改写为 `/media/{slug}/a.png`（由应用按需读取原文件返回，避免把内容目录暴露为静态根）。
- **代码块**：`pymdownx.highlight` 生成 `<div class="highlight"><pre>…`，配一份由 `pygmentize -S default -f html` 生成的 CSS。
- **Mermaid**：渲染时给 `language-mermaid` 代码块加 `class="mermaid"`，页面底部按需加载本地 `mermaid.min.js`（仅当页面存在该元素时）。
- **缓存策略**：`post.html` 即缓存。列表页对 `(page, tag, q)` 做 30 秒内存 TTL 缓存，够用且实现成本极低。

### 6.4 搜索设计（中文可用）

SQLite FTS5 默认分词器 `unicode61` 对中文按整段切分，等于搜不到。方案对比：

| 方案 | 做法 | 结论 |
| --- | --- | --- |
| A. FTS5 `trigram` 分词器 | `tokenize='trigram'`，中文按 3 字滑窗建索引 | **选它**。零额外依赖，天然支持子串匹配 |
| B. jieba 预分词 | 入库前把正文切成词，空格拼接后入 FTS | 需维护词典，新词/专有名词易漏，写入路径变重 |
| C. LIKE '%q%' | 直接模糊查询 | 2000 篇规模勉强可用，但无排序、无高亮，作兜底可以 |

> 前置条件：SQLite ≥ 3.34（`trigram` 引入版本）；Python 3.11 自带的 SQLite 已满足。启动时检测 `sqlite3.sqlite_version_info`，不满足则降级为 `LIKE` 方案并打印警告。

查询构造：

```sql
SELECT p.id, p.slug, p.title, p.summary, p.author, p.pub_date,
       snippet(post_fts, 2, '<mark>', '</mark>', '…', 24) AS snip,
       bm25(post_fts, 6.0, 3.0, 1.0, 2.0) AS score
FROM post_fts
JOIN post p ON p.id = post_fts.rowid
WHERE post_fts MATCH :q AND p.status = 'published'
ORDER BY score
LIMIT 20 OFFSET :off;
```

- 用户输入先做转义：去掉 FTS 元字符，按空白切词后每词加双引号，拼成 `"arkts" AND "状态"`；避免语法错误与注入。
- 排序权重：标题 6.0、摘要 3.0、正文 1.0、标签 2.0。
- 结果页展示 `snippet()` 摘要 + `<mark>` 高亮。
- 一期不引入拼音搜索；标签页与列表页承担大部分浏览场景。

### 6.5 数据模型

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS post (
    id            INTEGER PRIMARY KEY,
    slug          TEXT    NOT NULL UNIQUE,
    title         TEXT    NOT NULL,
    summary       TEXT    NOT NULL DEFAULT '',
    author        TEXT    NOT NULL DEFAULT '',
    series        TEXT,
    level         TEXT,
    status        TEXT    NOT NULL DEFAULT 'published',  -- published|draft|deleted
    pub_date      TEXT    NOT NULL,                      -- ISO8601，便于字符串排序
    updated_at    TEXT    NOT NULL,
    source_path   TEXT    NOT NULL UNIQUE,                -- content 内相对路径
    content_hash  TEXT    NOT NULL,
    raw_md        TEXT    NOT NULL,
    html          TEXT    NOT NULL,
    toc_json      TEXT    NOT NULL DEFAULT '[]',
    body_plain    TEXT    NOT NULL DEFAULT '',
    view_count    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_post_feed ON post(status, pub_date DESC);
CREATE INDEX IF NOT EXISTS idx_post_author ON post(author);

CREATE TABLE IF NOT EXISTS tag (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS post_tag (
    post_id INTEGER NOT NULL REFERENCES post(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tag(id)  ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);
CREATE INDEX IF NOT EXISTS idx_post_tag_tag ON post_tag(tag_id);

-- 独立 FTS 表（非 external content），读写都由 ingest 控制，逻辑最直观
CREATE VIRTUAL TABLE IF NOT EXISTS post_fts USING fts5(
    title, summary, body_plain, tags,
    tokenize = 'trigram'
);

CREATE TABLE IF NOT EXISTS ingest_log (
    id          INTEGER PRIMARY KEY,
    source_path TEXT NOT NULL,
    status      TEXT NOT NULL,   -- ok|skipped|error|deleted
    message     TEXT,
    content_hash TEXT,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ingest_created ON ingest_log(created_at DESC);
```

说明：

- `post_tag` 用关联表而非 JSON 字段，标签页查询与计数更直接；写入时 `INSERT OR IGNORE` 标签，再重建该文章的关联。
- 存储冗余（`raw_md` + `html` + `body_plain`）是刻意的：换渲染器、换分词方案时可离线重建，不必回读文件。
- 有意保留 `view_count`，一期可只写不展示。

---

## 7. 接口与页面设计

### 7.1 页面（只读，无需认证）

| 路径 | 说明 | 关键参数 |
| --- | --- | --- |
| `GET /` | 首页：最新文章 + 热门标签 + 站点公告 | `page`（默认 1，每页 20） |
| `GET /post/{slug:path}` | 文章详情，含 TOC 与上一篇/下一篇 | — |
| `GET /tag/{name}` | 标签下文章列表 | `page` |
| `GET /search` | 搜索结果页 | `q`、`page` |
| `GET /page/{name}` | 静态页面（about 等） | — |
| `GET /media/{slug}/assets/{file}` | 文章内图片（校验路径后按文件返回） | — |
| `GET /healthz` | 健康检查，返回 DB 可读 + 文章数 | — |

详情页布局：左侧正文（最大宽度 820px），右侧固定 TOC；顶部面包屑（首页 / 标签 / 标题）；文末展示标签、作者、更新时间、上一篇/下一篇。移动端断点 768px 时 TOC 折叠为顶部折叠面板。

### 7.2 管理接口（需认证）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/admin` | 管理页：文章表格、入库日志、失败计数、入口按钮 |
| `GET` | `/admin/editor` `/admin/editor/{slug}` | 编辑器页面（新建 / 编辑） |
| `GET` | `/admin/api/posts` | 文章列表（含 draft/deleted），支持 `q`、`status` |
| `POST` | `/admin/api/posts` | 新建文章：表单字段 `title/author/tags/summary/status/body`；也接受整篇带 Front Matter 的 `file` |
| `POST` | `/admin/api/preview` | 服务端预览：入参 `body`，返回与正式渲染一致的 HTML 片段 |
| `POST` | `/admin/api/media` | 上传图片，落盘到该文章 `assets/`，返回可插入正文的 URL |
| `PUT` | `/admin/api/posts/{slug}` | 覆盖更新（生成新 content_hash） |
| `DELETE` | `/admin/api/posts/{slug}` | 软删除（status=deleted），可选 `purge=true` 物理删文件 |
| `POST` | `/admin/api/ingest` | 触发全量/增量扫描，`mode=incremental|full` |
| `GET` | `/admin/api/ingest/logs` | 最近 200 条入库日志 |
| `POST` | `/admin/api/reindex` | 重建 FTS 与渲染结果（换插件的兜底操作） |

上传与写入要点：

- **slug 由标题转写**，服务端生成并检查冲突；客户端不接受路径参数，从根上消除路径穿越。
- 整篇上传只接受 `.md` / `.markdown`；图片接口只接受 `png/jpg/jpeg/gif/webp`。正文上限 5MB、图片上限 5MB，超出返回 413。
- 文件名统一走 `Path(name).name` + 字符白名单，**禁止 `..`、绝对路径、盘符**；落盘路径必须 `resolve()` 后仍位于 `content/posts/` 之内。
- 新建时同 slug 已存在返回 409，提示改用编辑；不做静默覆盖。
- 保存成功后同步调用 `ingest.sync_file()`，接口返回文章 slug 与访问链接，做到"保存即可见"。

示例（整篇 `.md` 上传，保留原 Front Matter）：

```http
POST /admin/api/posts
Content-Type: multipart/form-data; boundary=...

file=@ipc-overview.md
```

```json
{
  "slug": "2026/04-ipc-overview",
  "title": "OpenHarmony IPC 机制概览",
  "url": "/post/2026/04-ipc-overview",
  "status": "published",
  "warnings": []
}
```

### 7.3 网页编辑器（一期主通道）

- **表单字段**：标题、作者（默认取 Nginx 传来的 `X-Remote-User`，可改）、标签（回车成 token）、摘要（留空则由正文自动截取）、状态（发布 / 草稿）、正文。
- **正文输入**：等宽字体 textarea，Tab 插入两空格；工具栏只提供标题、粗体、行内代码、代码块、链接、表格、图片的"文本模板插入"，**不做富文本所见即所得**——学习笔记以代码块为主，源码编辑比富文本更可靠。
- **实时预览**：输入停顿 800ms 调 `POST /admin/api/preview`，复用**正式渲染流水线**（同一套扩展 + 同一套清洗），保证预览与最终页面一致；也避免浏览器端再引一套 Markdown 解析器造成"预览好看、发布变形"。
- **图片插入**：工具栏选图 → `POST /admin/api/media` → 存入 `content/posts/{slug}/assets/` → 返回 `/media/{slug}/assets/{file}` 并插入光标处。SVG 一期直接拒绝（可内嵌脚本，清洗成本不值当）。
- **并发保护**：编辑页携带创建时的 `content_hash`，提交时与服务端当前值比对，不一致返回 409 并提示刷新，防止两人同时编辑互相覆盖。
- **离开提醒**：有未保存修改时 `beforeunload` 拦截。
- 一期不做：自动保存草稿、历史版本 diff、协同编辑（历史版本由 8.6 的每日备份兜底）。

### 7.4 认证

- 一期：Nginx 对 `/admin/` 启用 `auth_basic`，账号由运维用 `htpasswd` 维护（3~10 人规模足够）。
- Nginx 在 `location /admin/` 中透传 `X-Remote-User $remote_user`，应用据此填默认作者，实现"写了谁"零成本记录；该头**必须由 Nginx 覆写**，不接受客户端传入，防止伪造。
- 应用层保留可选 `ADMIN_TOKEN`：存在该环境变量时，`/admin/api/*` 额外校验 `X-Admin-Token`，方便接口推送脚本使用（脚本不必携带 Basic 口令）。
- 只读页面不做认证，靠内网边界。若后续需要区分"谁能写 / 谁能看"，再引入应用内会话与用户表（见二期）。

---

## 8. 部署方案

> 目标服务器不保证能用 Docker，因此部署按 **systemd + venv** 给出，这也是唯一正式交付方式。容器化可作为后续可选项，不影响本期任何设计。

### 8.1 目录布局（单机）

```
/opt/ohblog/
├── app/                 # 代码（发布包解压或内网 Git 拉取）
├── .venv/
├── content/             # 内容根目录（文章与图片，每日备份）
├── data/
│   └── blog.db          # SQLite（WAL 伴生 -wal/-shm 文件）
├── static/
│   ├── css/  js/  vendor/mermaid.min.js  vendor/katex/
├── logs/
├── backup/
└── config.env           # 环境变量（权限 600）
```

### 8.2 配置项（环境变量）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `8000` | 只监听回环，由 Nginx 暴露 |
| `CONTENT_DIR` | `./content` | 内容根目录 |
| `DB_PATH` | `./data/blog.db` | SQLite 路径 |
| `SITE_TITLE` | `OH 学习笔记` | 站点名 |
| `PAGE_SIZE` | `20` | 列表每页条数 |
| `INGEST_ON_STARTUP` | `true` | 启动时增量扫描 |
| `SCAN_INTERVAL_SEC` | `30` | 兜底轮询间隔；`0` 表示关闭 |
| `WATCH_ENABLED` | `true` | 是否开启文件事件监听 |
| `MAX_UPLOAD_MB` | `5` | 单篇正文上限 |
| `MAX_IMAGE_MB` | `5` | 单张图片上限（png/jpg/gif/webp，拒绝 svg） |
| `ADMIN_TOKEN` | 空 | 非空时启用接口 token 校验 |

### 8.3 systemd 服务

```ini
# /etc/systemd/system/ohblog.service
[Unit]
Description=OH Teaching Blog
After=network.target

[Service]
Type=simple
User=ohblog
WorkingDirectory=/opt/ohblog/app
EnvironmentFile=/opt/ohblog/config.env
ExecStart=/opt/ohblog/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/ohblog/data /opt/ohblog/content /opt/ohblog/logs

[Install]
WantedBy=multi-user.target
```

### 8.4 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name ohblog.intra;

    client_max_body_size 8m;

    location /static/ {
        alias /opt/ohblog/static/;
        expires 7d;
        access_log off;
    }

    location /admin/ {
        auth_basic "OH Blog Admin";
        auth_basic_user_file /etc/nginx/ohblog.htpasswd;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Remote-User $remote_user;   # 覆写，供应用记录作者
        proxy_read_timeout 120s;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

> `proxy_read_timeout` 放宽到 120s，是为了让"全量重建索引"这类长请求不被中断；更稳妥的做法是全量重建走后台线程 + 前端轮询进度，一期可先同步。

### 8.5 内容持续更新

**主通道：网页端写作**

- 写作者打开 `/admin` → "写文章" → 填标题/标签/摘要/正文 → 需要时插图 → 保存。
- 保存路径：表单字段 → 服务端生成 Front Matter → 写入 `content/posts/{年}/{月}-{slug}/index.md` → **立即**调用 `sync_file()` → 返回访问链接。不依赖文件监听，保存即可见。
- 后续编辑走同一页面的 `PUT`，覆盖同一文件，`content_hash` 变化触发重新渲染。

**批量导入：手工投放文件**

- 首次迁移历史笔记时，把整目录拷进 `content/posts/`，`POST /admin/api/ingest?mode=full` 一次扫完；也用作批量补录/应急修复手段。
- 文件监听（`watchdog`）+ 30 秒兜底轮询，保证手工投放的文件也能被发现；容器/网络盘上事件不可靠时，兜底轮询是唯一保障。

**可选：接口推送**

- 自动化脚本（源码分析产出、周报生成等）用 `POST /admin/api/posts` + `X-Admin-Token` 投递，适合已有流水线的团队。

三者收敛保证：**都产生磁盘文件 → `sync_file()` → 内容哈希幂等**。网页端没有"直接写库"的旁路，因此不会出现数据库与文件不一致。

### 8.6 备份

- 每日 02:00，两个备份对象一起打包：
  - `sqlite3 data/blog.db ".backup 'backup/blog-$(date +%F).db'"`（`.backup` 是热备，不锁读）；
  - `tar czf backup/content-$(date +%F).tar.gz content/`（文章与图片的原始资产）。
- 各保留 14 天，产物 `rsync` 到内网 NAS。
- 恢复顺序：先还原 `content/`，再选择"还原 `blog.db`"（秒级恢复）或 `POST /admin/api/ingest?mode=full`（全量重建，用于库损坏）。两条路都验证过才算备份有效，部署验收时各演练一次。

---

## 9. 性能与容量

| 场景 | 估算 | 说明 |
| --- | --- | --- |
| 首屏列表 | 1 次 SQL + 1 次模板渲染 | 20 条分页，命中 `idx_post_feed`，亚毫秒级 |
| 详情页 | 1 次主键/唯一索引查询 | HTML 已预渲染，无 CPU 密集操作 |
| 搜索 | FTS5 trigram MATCH | 2000 篇 × 平均 5KB ≈ 10MB 索引，查询 10ms 量级 |
| 全量重建 | 2000 篇 × (解析 + 渲染 + 清洗) | 单篇 5~15ms，全量约 20~30s，可接受 |
| 存储 | 文本冗余 3 份 + 索引 | 2000 篇约 80~150MB（不含图片） |
| 内存 | 单进程 Python + 模板缓存 | 150~250MB |

结论：单 worker + SQLite 完全覆盖一期，**不需要任何缓存中间件**。若未来文章量达到万级或并发上升，升级路径是 SQLite → PostgreSQL，FTS5 → `pg_trgm`/`zhparser`，应用层接口不变。

---

## 10. 安全设计

| 风险 | 措施 |
| --- | --- |
| Markdown 内嵌恶意 HTML/JS | `nh3` 白名单清洗，禁止 `script`/`iframe`/`on*`/`javascript:` URL |
| 上传路径穿越 | 文件名取 basename、拒绝 `..`、落盘后校验 `resolve()` 在内容根内 |
| 上传体积/类型滥用 | 扩展名白名单 + 5MB 限制 + Nginx `client_max_body_size` |
| 管理接口未授权 | Nginx Basic Auth（+ 可选 `X-Admin-Token`） |
| 伪造作者身份 | `X-Remote-User` 由 Nginx 覆写，应用不读取客户端传入的同名头 |
| 并发编辑互相覆盖 | 提交携带 `content_hash`，与库中不一致返回 409 |
| FTS 查询语法注入 | 用户输入按词加引号并转义元字符 |
| XSS 通过标题/作者注入 | 模板层 Jinja2 自动转义，`html` 字段用 `|safe` 前必经清洗 |
| 图片资源越权读取 | `/media` 只解析到 `slug` 对应目录，禁止 `..` 与符号链接跳出 |
| SQLite 写锁冲突 | 单写线程 + `busy_timeout=5000` |
| 信息泄露 | 关闭调试页与详细堆栈；异常统一返回 500 页面，细节写日志 |

---

## 11. 里程碑与验收

### M1 骨架可用

FastAPI + Jinja2 跑通，SQLite 建表，首页/详情页能渲染一篇硬编码 Markdown；静态资源本地化（Pygments CSS）。

### M2 内容入库

`ingest` 服务完成：Front Matter 解析、渲染、清洗、幂等、错误隔离、`ingest_log`；启动全量扫描可用。

### M3 浏览与检索

分页列表、标签页、详情页 TOC、搜索页（FTS5 trigram）、相对链接与图片重写。

### M4 后台与部署

编辑器（新建/编辑/服务端预览/插图）、文章列表与删除、重建索引、入库日志页面；Nginx + systemd 部署，备份与恢复脚本，运维手册一页纸。

### M5 试用与收尾

真实历史笔记导入（≥50 篇，手工投放 + 全量扫描），修复渲染兼容问题，补齐错误提示与空态页面，组织 3~5 名同事试用一周并收集问题。

### 验收标准

1. 向 `content/posts/` 放入 100 篇历史笔记，执行全量扫描，**全部入库**，错误清单为空或可解释。
2. 网页端新建一篇含标题/标签/代码块/图片的文章，保存后**立即**能在站内打开，且刷新后内容一致。
3. 再次编辑该文并保存，详情页 5 秒内体现变化；提交陈旧 `content_hash` 时返回 409 且不覆盖他人修改。
4. 搜索"状态管理""ArkTS""分布式软总线"等中英文关键词，均能命中并高亮。
5. 含表格、代码块、Mermaid、相对图片的文章渲染正常，代码高亮正确。
6. 未认证访问 `/admin/` 返回 401；认证后作者字段默认取登录用户名。
7. 单篇正文含 `<script>alert(1)</script>` 时，页面源码中不出现可执行脚本；SVG 图片上传被拒绝。
8. 服务重启后免手工操作即可恢复全部内容；`data/` 删除后仅凭 `content/` 可完整重建。
9. 按 8.6 演练一次备份与恢复，`blog.db` 恢复与全量重建两条路均成功。

---

## 12. 二期展望（不在一期实现）

- 评论/批注（内网实名，基于 Basic Auth 用户名）
- 用户体系与阅读进度、收藏
- 文章互链图谱（解析站内链接生成关系图）
- 目录自动导航 + 学习路线（按 `series`/`level` 聚合）
- 图片自动压缩与 WebP 转换（Pillow，入库时处理）
- 拼音检索、搜索热词统计
- 草稿自动保存与历史版本 diff（版本表或每日快照对比）

---

## 13. 已确认事项与遗留问题

已确认（影响方案走向，本文已按此定稿）：

| # | 事项 | 结论 |
| --- | --- | --- |
| 1 | 文章更新主路径 | **只用网页上传**，编辑器与图片上传为一期核心；文件投放与接口推送降级为辅助手段 |
| 2 | 图片上传 | 编辑器内逐张上传，落入该文 `assets/` 目录 |
| 3 | 部署方式 | **systemd + venv 单进程**，不依赖 Docker |

仍待确认：

| # | 事项 | 影响 | 建议 |
| --- | --- | --- | --- |
| 4 | 是否有内网域名与证书 | 影响 Nginx 配置（是否上 HTTPS） | 有域名就上 HTTPS，否则纯 HTTP 内网 |
| 5 | 是否需要账号体系区分"谁能写" | 决定要不要做用户表 | 一期用 Nginx 共享账号 + `X-Remote-User` 记作者，够用 |
| 6 | 是否需要保留历史版本对比 | 决定是否存 revision 表 | 一期靠每日备份 + 覆盖式保存，不建表 |
| 7 | 图片单张体积上限与总量配额 | 影响磁盘规划与备份体积 | 单张 5MB，`content/` 总量 2GB 预警，超限只告警不阻断 |
