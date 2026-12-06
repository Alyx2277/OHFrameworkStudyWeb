# 入坑开源鸿蒙 · FallinOpenHarmony

开源的 OpenHarmony 框架学习博客。文章以 Markdown 维护，保存即发布；视觉采用「量化线场」——把标记解构为四档竖线，颜色取自 OpenHarmony 标记本身。

## 当前状态

一期仍在开发中，仓库现包含四样东西：

- `docs/`：一期技术方案与前端设计语言
- `web/`：多页静态原型与静态资源，无需构建
- `app/`：FastAPI 后端，负责 Markdown 入库、SQLite 索引与页面渲染
- `content/`：公开与私有内容；公开部分参与入库，私有部分被 git 忽略

原型已实现：线场渲染的 OpenHarmony 标记、文章列表与标签筛选、前端搜索，以及人员组成、代码仓拉取说明、产品列表、Framework 与 Kernel & Drive 两个专精页；包含响应式布局与 `prefers-reduced-motion` 支持。

后端已实现：`content/public/intro/` 扫描入库、Front Matter 解析、Markdown 渲染与 HTML 白名单清洗、标签归档、首页/详情/标签/搜索/人员页，以及手动的重新入库接口。热加载、网页上传与编辑器尚未实现。

## 快速预览

需要 Python 3：

```powershell
python -m http.server 8000 --directory web
```

打开 <http://localhost:8000>。此时看到的是 `web/` 下的静态原型。

## 运行后端

需要 Python 3.11+：

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

打开 <http://127.0.0.1:8000>，页面由 SQLite 中的数据渲染；`/people` 读 `person` 表。

文章以 `content/public/intro/` 下的 Markdown 为准，服务启动时自动入库。新增或修改文件后执行一次
`.venv\Scripts\python -m app.cli ingest`（或 `POST /admin/api/ingest`）即可，一期不做文件热加载。

## 规划架构

- **后端**：Python 3.11+ / FastAPI / Uvicorn（单进程）
- **数据**：SQLite（WAL）；Markdown 文件是唯一事实来源，数据库只做索引与渲染缓存。搜索一期先用 `LIKE`，后续升级 FTS5 trigram
- **前端**：Jinja2 服务端渲染 + 原生 CSS/JS，静态资源全部本地化，不依赖公网 CDN
- **写作**：网页编辑器，支持 Markdown 源码、实时预览与逐张插图，保存后增量入库
- **部署**：Nginx + systemd，单机部署（适合内网或私有环境）

## 目录结构

```
.
├── app/                      # FastAPI 后端
│   ├── main.py               # 应用装配：路由、模板、静态目录
│   ├── config.py             # 路径与环境变量
│   ├── db.py                 # SQLite 建表与连接
│   ├── ingest.py             # Markdown 入库：解析、渲染、落库、归档标签
│   ├── render.py             # Markdown → HTML / 目录 / 纯文本 + 清洗
│   ├── query.py              # 列表、详情、标签、搜索、人员
│   ├── cli.py                # 命令行：ingest / add-person / list-people
│   └── templates/            # Jinja2 模板
├── content/                  # 内容根目录（唯一事实来源，可整目录备份）
│   ├── public/               # 公开内容，参与入库与展示
│   │   └── intro/            # 入门，首页展示
│   │       ├── 2026/03-arkts-state/index.md   # 目录形式：适合带配图的长文
│   │       └── 2026/04-ipc-overview.md        # 单文件形式：短笔记
│   └── private/              # 私有内容，被 .gitignore 忽略，一期不实现
│       ├── expert/           # 专精（仅 .gitkeep 入库）
│       ├── repo/             # 代码仓
│       └── products/         # 产品
├── data/blog.db              # SQLite 索引（自动生成，可删可重建）
├── docs/
│   ├── design-v1.md          # 一期技术方案：入库、索引、搜索、部署
│   ├── design-language.md    # 前端设计语言与线场实现规格
│   ├── design.md             # 量化线场风格参考
│   └── stylekit-brand-line-cards.html
├── web/                      # 多页静态原型与静态资源
│   ├── index.html            # 静态原型首页
│   ├── people.html           # 静态原型人员页
│   ├── repo.html             # 代码仓拉取说明
│   ├── products.html         # 产品列表
│   ├── framework.html        # Framework 专精
│   ├── kernel.html           # Kernel & Drive 专精
│   └── assets/{css,js,img}   # 由后端挂在 /assets
└── assets/pic/               # 原始 logo
```

## 写作规范

- **公开·入门**：`content/public/intro/`，参与入库，展示在首页与标签页；
- **私有**：`content/private/{expert,repo,products}/`，已被 `.gitignore` 忽略，一期只保留目录骨架、不参与入库；
- 文章语法（目录形式、Front Matter、tag 归属、Markdown 支持范围、相对链接与图片）见 [文章语法规范](docs/content-spec.md)。

入库命令：`python -m app.cli ingest`，或 `POST /admin/api/ingest`。

### 人员表

`person` 表三个字段：`name`（姓名）、`role`（职务/分组）、`expertise`（擅长内容）。

```powershell
.venv\Scripts\python -m app.cli add-person 张三 --role "Framework 组" --expertise "ArkTS 状态管理"
.venv\Scripts\python -m app.cli list-people
```

同一姓名再次执行即更新；`/people` 页面按 `sort_order`、`id` 顺序展示。

## 文档

- [文章语法规范](docs/content-spec.md)
- [一期技术方案](docs/design-v1.md)
- [前端设计语言](docs/design-language.md)

## 说明

- 原型中的文章、成员、产品与模块状态均为占位数据，文章链接暂时指向页内锚点。
- 本仓库为开源版本：前后端代码与通用设计文档均开源；内部技术文档与运营资料另行维护，不包含在本仓库。
