# 文章语法与内容规范

| 项目 | 内容 |
| --- | --- |
| 适用范围 | `content/` 下所有 Markdown 文章 |
| 入库实现 | `app/ingest.py`、`app/render.py` |
| 最后同步 | 2026-12（与当前代码一致） |

本文是写作与入库的唯一口径：按此格式写完，执行一次入库即可在站内看到。

---

## 1. 目录与归属

内容按"公开 / 私有"分两块存放：

```
content/
├── public/                 # 公开内容：会被扫描入库、展示在站点
│   └── intro/              # 入门：首页与标签页展示的文章
│       ├── 2026/
│       │   ├── 03-arkts-state/
│       │   │   ├── index.md
│       │   │   └── assets/          # 该文配图
│       │   └── 04-ipc-overview.md   # 单文件文章
└── private/                # 私有内容：被 .gitignore 忽略
    ├── expert/             # 专精：/expert 页面直接读取，不入库
    │   ├── framework/
    │   ├── kernel/
    │   ├── application/
    │   ├── test/
    │   ├── platform/
    │   └── others/
    ├── repo/               # 代码仓：/repo 页面读取 代码仓.md
    └── products/           # 产品
```

| 目录 | 是否入库 | 是否进 Git | 用途 |
| --- | --- | --- | --- |
| `content/public/intro/` | 是 | 是 | 公开·入门，首页展示 |
| `content/private/expert/` | 否（页面直接读取） | 否 | 私有·专精，`/expert` |
| `content/private/repo/` | 否（页面直接读取） | 否 | 私有·代码仓，`/repo` |
| `content/private/products/` | 否（一期未实现） | 否 | 私有·产品 |

私有内容的忽略规则写在 `.gitignore`：

```gitignore
content/private/*
!content/private/.gitkeep
!content/private/*/
content/private/*/*
!content/private/*/.gitkeep
```

- 私有文章可以照常落在 `content/private/{expert,repo,products}/`，`git status` 不会看到它们；
- 只提交各级 `.gitkeep`，保证目录骨架在仓库里存在；
- 新增下一层私有子目录时，只需创建目录并放一个 `.gitkeep`，规则已按通配写好。

> 私有内容不参与入库。代码仓与专精页使用独立路由直接读取文件，不复用 `/post/`；产品页尚未实现。

### 1.1 专精板块目录

`content/private/expert/` 下每个板块一个目录，`/expert` 单页通过 `?track=` 切换：

| 目录 | 页面标签 | 访问地址 |
| --- | --- | --- |
| `framework/` | Framework | `/expert?track=framework` |
| `kernel/` | Kernel & Drive | `/expert?track=kernel` |
| `application/` | Application | `/expert?track=application` |
| `test/` | Test | `/expert?track=test` |
| `platform/` | Platform | `/expert?track=platform` |
| `others/` | Others | `/expert?track=others` |

板块内的文件规则：

- `index.md`：板块总览，显示在板块内容顶部；
- `*.md`：板块笔记，列在“笔记”列表，详情地址为 `/expert/{板块}/{文件名}`；
- `*/index.md`：目录形式笔记，详情地址为 `/expert/{板块}/{目录名}`，配图放同目录 `assets/`，正文用 `./assets/x.png` 引用；
- 以 `.` 或 `_` 开头的文件/目录不展示；
- `title`、`date`、`summary` 读 Front Matter，缺省时分别取首个一级标题、文件修改时间与正文前 120 字；
- 专精内容不经过入库，改完文件刷新页面即可；图片经 `/media/expert/...` 白名单提供，Markdown 源文件不能直接下载。

---

## 2. 文件与 URL

**文件路径就是 slug，也是 URL**，标题改动不会改变链接。

| 文件 | slug | 访问地址 |
| --- | --- | --- |
| `content/public/intro/2026/03-arkts-state/index.md` | `2026/03-arkts-state` | `/post/2026/03-arkts-state` |
| `content/public/intro/2026/04-ipc-overview.md` | `2026/04-ipc-overview` | `/post/2026/04-ipc-overview` |

规则：

- 单文件适合短笔记；目录 + `index.md` 适合带配图的长文。
- 目录名建议 `{两位月份}-{英文短名}`，如 `03-arkts-state`；不转拼音、不用空格与中文路径，避免编码问题。
- 以 `.` 或 `_` 开头的文件/目录不入库（可用来放临时稿）。
- 文件删除后重新入库，对应文章状态置为 `deleted`，不再对外展示，数据库记录保留。
- 同一 slug 只对应一个文件，重命名目录等于换 URL。

---

## 3. Front Matter

文件开头用 YAML 写元信息，以 `---` 包裹：

```markdown
---
title: ArkTS 状态管理：从 @State 到 ObservedProperty
date: 2026-03-12
author: 张三
tags: [ArkTS, 状态管理, 源码分析]
summary: 把状态刷新拆成观察、标脏、重渲染三段，逐段对照 ArkUI 的源码实现。
status: published
series: OpenHarmony 入门
level: intermediate
---

正文从这里开始……
```

| 字段 | 类型 | 必填 | 缺省行为 |
| --- | --- | --- | --- |
| `title` | 字符串 | 否 | 取正文第一个 `#` 一级标题，再缺省用 slug |
| `date` | `YYYY-MM-DD` | 否 | 取文件修改时间 |
| `author` | 字符串 | 否 | 空，页面显示"未署名" |
| `tags` | 数组或逗号分隔字符串 | 否 | 空数组，见第 4 节 |
| `summary` | 字符串 | 否 | 取正文前 120 字纯文本 |
| `status` | `published` / `draft` | 否 | `published`；`draft` 不入列表、详情返回 404 |
| `series` | 字符串 | 否 | 空，仅详情页展示 |
| `level` | `beginner` / `intermediate` / `advanced` | 否 | 空，仅详情页展示 |

校验与失败处理：

- Front Matter 不是合法 YAML 时，该篇记一条 `error` 入库日志并跳过，不影响其他文章；
- 单篇失败可以在 `ingest_log` 表或入库返回结果里看到；
- 字段值一律按字符串取用，超长内容建议放正文而不是 Front Matter。

---

## 4. tag 规范

### 4.1 怎么写

两种写法等价，推荐数组：

```yaml
tags: [ArkTS, 状态管理, 源码分析]
```

```yaml
tags: ArkTS, 状态管理, 源码分析
```

### 4.2 入库时如何处理

- 去首尾空白、把连续空白压成一个空格、去掉开头的 `#`；
- 去重，最多保留 **8 个**；
- `/` 会被替换成 `-`（因为标签名直接进 URL）；
- 名称截断到 24 字符。

### 4.3 归档结果

- 写入 `tag` 表与 `post_tag` 关联表；没有文章引用的标签会被自动清理；
- 首页标签按钮、`/tag/{标签名}` 页、文章底部标签全部由数据库生成，新增标签不需要改代码；
- 标签名即 URL：`/tag/ArkTS`，中文可直接用（URL 会自动编码）。

### 4.4 命名建议

| 建议 | 说明 |
| --- | --- |
| 用短名词 | `ArkTS`、`分布式`、`性能`，不要写整句 |
| 不写序号 | 用 `入门` 而不是 `01-入门` |
| 控制数量 | 每篇 2~4 个，最多 8 个；标签过多会稀释归档 |
| 不用 `/` 与特殊符号 | 会被替换或影响 URL 可读性 |
| 标签不决定路径 | 文章 URL 只由文件路径决定 |

---

## 5. 正文语法

Markdown 渲染使用 Python-Markdown + pymdown-extensions，已启用：

| 能力 | 写法 |
| --- | --- |
| 表格 | 标准管道表格 |
| 围栏代码块 + 高亮 | ` ```ts ` 指定语言，服务端 Pygments 着色 |
| 提示块 | `!!! note "标题"`、`!!! warning`、`!!! tip`（缩进 4 空格写内容） |
| 任务列表 | `- [ ] 待办` / `- [x] 已完成` |
| 脚注 | `[^1]` + 文末 `[^1]: 说明` |
| 删除线、上下标 | `~~删除~~`、`^上标^`、`~下标~` |
| 目录 | 二、三级标题自动生成右侧目录与锚点 |

### 5.1 行内 HTML

允许但会清洗：`kbd`、`details`、`sup`、`sub` 等保留；`script`、`iframe`、`style` 以及 `on*` 事件属性、`javascript:` 链接会被剔除。

### 5.2 代码块示例

````markdown
```ts
const count = new ObservedPropertySimplePU(0, this, "count");
```
````

### 5.3 提示块示例

```markdown
!!! note "常见误区"
    连续多次 set 不会触发多次刷新，标脏是幂等的。
```

---

## 6. 图片与链接

### 6.1 站内图片

目录形式文章把图片放到同目录 `assets/`，正文用相对路径：

```markdown
![生命周期](./assets/lifecycle.png)
```

入库时自动改写为 `/media/posts/2026/03-arkts-state/assets/lifecycle.png`，由后端按文件返回，不暴露内容目录。

- 单文件文章如需配图，建议改成目录 + `index.md` 形式；
- 外链图片（`https://`）不做改写，但内网环境可能加载失败，优先本地图片；
- 一期不做图片压缩与格式转换。

### 6.2 站内链接

指向另一篇 Markdown 的相对链接会被改写为文章地址：

```markdown
下一篇看跨进程通信：[IPC 机制概览](../04-ipc-overview.md)
```

→ `/post/2026/04-ipc-overview`

`http(s)` 外链、`#锚点`、以 `/` 开头的绝对路径保持原样。

---

## 7. 入库流程与命令

```
扫描 content/public/intro → 内容哈希（SHA-256）→ 相同则跳过
  → 解析 Front Matter → 渲染 HTML/目录/纯文本 → 白名单清洗
  → 写 post、tag、post_tag、ingest_log → 提交事务
```

- **幂等**：内容未变的文件不会重复处理；
- **失败隔离**：单篇出错只记日志，不影响整批；
- **不做热加载**：改动文件后需要手动触发一次入库。

```powershell
# 手动入库（新增/修改/删除文章后都执行这一条）
.venv\Scripts\python -m app.cli ingest

# 或服务运行中调用接口
curl.exe -X POST http://127.0.0.1:8000/admin/api/ingest
```

服务启动时也会自动执行一次增量扫描；返回 `{'ok': 1, 'skipped': 2, 'error': 0, 'deleted': 0}` 表示新增 1 篇、跳过 2 篇、无错误。

---

## 8. 发布前检查清单

- [ ] 文章放在 `content/public/intro/` 下（私有内容放 `content/private/expert/`）；
- [ ] 文件名/目录名用英文短名，URL 不会因改标题而变化；
- [ ] Front Matter 的 YAML 合法，`date` 为 `YYYY-MM-DD`；
- [ ] `tags` 数量 2~4 个，无 `/` 与多余标点；
- [ ] 图片放同目录 `assets/`，用 `./assets/...` 引用；
- [ ] 代码块标注语言，提示块用 `!!! note` 语法；
- [ ] 站内链接用相对 `.md` 路径；
- [ ] 执行 `python -m app.cli ingest`，确认 `error` 为 0；
- [ ] 打开文章页检查代码高亮、目录、图片与标签显示正常。
