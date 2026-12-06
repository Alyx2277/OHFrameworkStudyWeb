# 入坑开源鸿蒙 · FallinOpenHarmony

开源的 OpenHarmony 框架学习博客。文章以 Markdown 维护，保存即发布；视觉采用「量化线场」——把标记解构为四档竖线，颜色取自 OpenHarmony 标记本身。

## 当前状态

一期仍在开发中，仓库现包含两样东西：

- `docs/`：一期技术方案与前端设计语言
- `web/`：可运行的多页静态原型，无需构建

原型已实现：线场渲染的 OpenHarmony 标记、文章列表与标签筛选、前端搜索，以及人员组成、代码仓拉取说明、产品列表、Framework 与 Kernel & Drive 两个专精页；包含响应式布局与 `prefers-reduced-motion` 支持。

## 快速预览

需要 Python 3：

```powershell
python -m http.server 8000 --directory web
```

打开 <http://localhost:8000>。

## 规划架构

- **后端**：Python 3.11+ / FastAPI / Uvicorn（单进程）
- **数据**：SQLite（WAL + FTS5 trigram）；Markdown 文件是唯一事实来源，数据库只做索引与渲染缓存
- **前端**：Jinja2 服务端渲染 + 原生 CSS/JS，静态资源全部本地化，不依赖公网 CDN
- **写作**：网页编辑器，支持 Markdown 源码、实时预览与逐张插图，保存后增量入库
- **部署**：Nginx + systemd，单机部署（适合内网或私有环境）

## 目录结构

```
.
├── docs/
│   ├── design-v1.md          # 一期技术方案：入库、索引、搜索、部署
│   ├── design-language.md    # 前端设计语言与线场实现规格
│   ├── design.md             # 量化线场风格参考
│   └── stylekit-brand-line-cards.html
├── web/                      # 多页静态原型
│   ├── index.html            # 首页与最新笔记
│   ├── people.html           # 人员组成
│   ├── repo.html             # 代码仓拉取说明
│   ├── products.html         # 产品列表
│   ├── framework.html        # Framework 专精
│   ├── kernel.html           # Kernel & Drive 专精
│   └── assets/{css,js,img}
└── assets/pic/               # 原始 logo
```

## 文档

- [一期技术方案](docs/design-v1.md)
- [前端设计语言](docs/design-language.md)

## 说明

- 原型中的文章、成员、产品与模块状态均为占位数据，文章链接暂时指向页内锚点。
- 本仓库为开源版本：前后端代码与通用设计文档均开源；内部技术文档与运营资料另行维护，不包含在本仓库。
