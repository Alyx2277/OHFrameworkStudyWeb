# 入坑开源鸿蒙 · FallinOpenHarmony

开源的 OpenHarmony 框架学习博客。文章以 Markdown 维护，保存即发布；视觉采用「量化线场」——把标记解构为四档竖线，颜色取自 OpenHarmony 标记本身。

## 当前状态

一期仍在开发中，仓库现包含四样东西：

- `docs/`：一期技术方案、前端设计语言与文章语法规范
- `app/`：FastAPI 后端，负责 Markdown 入库、SQLite 索引与页面渲染
- `content/`：公开与私有内容；公开部分参与入库，私有部分被 git 忽略
- `web/`：静态资源（CSS/JS/图片）与尚未接入后端的占位页

页面现状：首页、文章详情、标签、搜索、人员全部由后端从 `content/` 与 SQLite 实时渲染，没有前端模拟数据；代码仓页直接渲染 `content/private/repo/代码仓.md`；专精页读取 `content/private/expert/` 下各板块目录，单页切换；产品页为占位页。

## 运行

需要 Python 3.11+：

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

打开 <http://127.0.0.1:8000>。首页文章来自 `content/public/intro/`，人员来自 `person` 表，模板里没有硬编码示例。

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
│   ├── expert.py             # 专精目录读取：板块总览、笔记列表与详情
│   ├── query.py              # 列表、详情、标签、搜索、人员
│   ├── cli.py                # 命令行：ingest / add-person / list-people
│   └── templates/            # Jinja2 模板
├── content/                  # 内容根目录（唯一事实来源，可整目录备份）
│   ├── public/               # 公开内容，参与入库与展示
│   │   └── intro/            # 入门，首页展示
│   │       ├── 2026/03-arkts-state/index.md   # 目录形式：适合带配图的长文
│   │       └── 2026/04-ipc-overview.md        # 单文件形式：短笔记
│   └── private/              # 私有内容，被 .gitignore 忽略，只把目录骨架入库
│       ├── expert/           # 专精：各板块一个目录，页面直接读取
│       │   ├── framework/    #   Framework
│       │   ├── kernel/       #   Kernel & Drive
│       │   ├── application/  #   Application
│       │   ├── test/         #   Test
│       │   ├── platform/     #   Platform
│       │   └── others/       #   Others
│       ├── repo/             # 代码仓（页面直接读取 代码仓.md）
│       └── products/         # 产品
├── data/blog.db              # SQLite 索引（自动生成，可删可重建）
├── docs/
│   ├── design-v1.md          # 一期技术方案：入库、索引、搜索、部署
│   ├── design-language.md    # 前端设计语言与线场实现规格
│   ├── design.md             # 量化线场风格参考
│   └── stylekit-brand-line-cards.html
├── web/                      # 静态资源与占位页
│   ├── products.html         # 产品（占位）
│   └── assets/{css,js,img}   # 由后端挂在 /assets
└── assets/pic/               # 原始 logo
```

## 写作规范

- **公开·入门**：`content/public/intro/`，参与入库，展示在首页与标签页；
- **私有**：`content/private/{expert,repo,products}/`，已被 `.gitignore` 忽略，只提交目录骨架；
- **私有·专精**：`content/private/expert/{framework,kernel,application,test,platform,others}/`，每个板块放 `index.md` 作总览、其余 `.md` 或 `*/index.md` 作笔记，`/expert` 页面直接读取，不入库；
- 文章语法（目录形式、Front Matter、tag 归属、Markdown 支持范围、相对链接与图片）见 [文章语法规范](docs/content-spec.md)。

入库命令：`python -m app.cli ingest`，或 `POST /admin/api/ingest`。

### 人员表

`person` 表三个字段：`name`（姓名）、`role`（职务/分组）、`expertise`（擅长内容）。

```powershell
.venv\Scripts\python -m app.cli add-person 张三 --role "Framework 组" --expertise "ArkTS 状态管理"
.venv\Scripts\python -m app.cli list-people
```

同一姓名再次执行即更新；`/people` 页面按 `sort_order`、`id` 顺序展示。

也可以直接打开 `/people`，点「编辑名单」在弹窗里新增、修改或删除成员，保存后页面自动刷新。编辑接口 `/admin/api/people` 目前未做鉴权，仅适合本地或内网部署，对外发布前需要补访问控制。

## 文档

- [文章语法规范](docs/content-spec.md)
- [一期技术方案](docs/design-v1.md)
- [前端设计语言](docs/design-language.md)

## 说明

- 代码仓页内容取自私有目录 `content/private/repo/代码仓.md`，专精页内容取自 `content/private/expert/` 下各板块目录，修改文件即更新页面；产品页仍为占位页；首页与人员页不含模拟数据。
- 本仓库为开源版本：前后端代码与通用设计文档均开源；内部技术文档与运营资料另行维护，不包含在本仓库。
