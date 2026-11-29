# 量化线场 — 风格参考

> 把一张标记的明暗翻译成四档竖线，结构和留白都交给它。

**Theme:** light

量化线场是一套生成式身份系统：任意一张标记图被采样成网格，每个格子的亮度被量化到四档之一，再用对应线宽的竖线画出来。核心规则是「不允许连续线宽」——只有四档，一旦变成渐变就失去了它的机械感。线场会缓慢漂移，交互时给一次带衰减的弹簧位移，并尊重 prefers-reduced-motion。版面上纸面是暖白（#fafaf8），线场装在 17px 圆角的卡片里，卡片底色决定对比：浅灰、纯蓝或近黑。文字三层：衬线标题、无衬线界面文字、等宽坐标。

## Colors

| Name | Value | Token | Role |
|---|---|---|---|
| Paper | `#fafaf8` | `--color-paper` | 页面画布。暖白偏灰，让线场的细线不至于扎眼。 |
| Ink | `#202220` | `--color-ink` | 全部文字与最深一档线。带一点绿的黑，比纯黑柔和。 |
| Pale Card | `#eeeeeb` | `--color-pale-card` | 浅色线场卡片底。适合展示低对比的标记。 |
| Electric Blue | `#2152e7` | `--color-electric-blue` | 高对比线场卡片底与主强调。是这套系统唯一的彩色场。 |
| Detection Blue | `#267dff` | `--color-detection-blue` | 聚焦环、扫描线与交互反馈。只做 2px 以下的线。 |
| Signal Red | `#ec353e` | `--color-signal-red` | 唯一的警示色，用于越界参数与错误状态。 |
| Night Field | `#111212` | `--color-night-field` | 深色线场卡片底，用于展示高亮度标记。 |

## Typography

### Instrument Serif — 标题与展览式大字。衬线提供人文的一侧，与线场的机械形成对位。

- **Substitute:** Georgia, 'Songti SC', serif
- **Weights:** 400
- **Sizes:** 24, 32, 48, 60
- **Line height:** 1.02 (display), 1.1 (headings), 1.6 (body)
- **Letter spacing:** -0.02em on display, 0.12em on uppercase labels

### Inter — 界面文字、注释与按钮。保持极小，不与线场抢注意力。

- **Substitute:** system-ui, -apple-system, sans-serif
- **Weights:** 400, 500
- **Sizes:** 12, 13, 14, 15
- **Line height:** 1.4 (display), 1.4 (headings), 1.6 (body)
- **Letter spacing:** 0 on display, 0.08em on uppercase labels

### JetBrains Mono — 坐标、参数与四档线宽标注。等宽让参数表可以对齐。

- **Substitute:** ui-monospace, SFMono-Regular, Menlo, monospace
- **Weights:** 400
- **Sizes:** 11, 12
- **Line height:** 1.4 (display), 1.4 (headings), 1.5 (body)
- **Letter spacing:** 0 on display, 0.04em on uppercase labels

### Type Scale

| Role | Family | Weight | Size | Line Height | Letter Spacing | Token |
|---|---|---|---|---|---|---|
| display | Instrument Serif | 400 | 60px | 1.02 | -0.02em | `--text-display` |
| heading-lg | Instrument Serif | 400 | 48px | 1.05 | — | `--text-heading-lg` |
| heading | Instrument Serif | 400 | 32px | 1.1 | — | `--text-heading` |
| body | Inter | 400 | 14px | 1.6 | — | `--text-body` |
| body-sm | Inter | 400 | 13px | 1.55 | — | `--text-body-sm` |
| label | Inter | 500 | 12px | 1.4 | 0.08em | `--text-label` |
| coordinate | JetBrains Mono | 400 | 11px | 1.4 | 0.04em | `--text-coordinate` |

## Spacing & Layout

**Base unit:** 8px
**Density:** comfortable

### Spacing Scale

| Name | Value | Token |
|---|---|---|
| 8 | 8px | `--spacing-8` |
| 16 | 16px | `--spacing-16` |
| 24 | 24px | `--spacing-24` |
| 28 | 28px | `--spacing-28` |
| 48 | 48px | `--spacing-48` |
| 56 | 56px | `--spacing-56` |
| 64 | 64px | `--spacing-64` |
| 96 | 96px | `--spacing-96` |
| 112 | 112px | `--spacing-112` |

### Border Radius

| Element | Value |
|---|---|
| cards | 17px |
| buttons | 999px |
| inputs | 12px |

- **Page max-width:** 1280px
- **Section gap:** 96px
- **Card padding:** 28px
- **Element gap:** 16px

## Components

### Line Field Card

**Role:** 线场容器与作品卡

17px 圆角、内边距 28px、宽高比 0.70、最小高度 460px、overflow hidden。底色三选一（#eeeeeb、#2152e7、#111212）。线场画布铺满卡片，线条只有四档宽度（1px、2px、3px、4px），颜色取卡片底色的对比色（浅底用墨、深底用纸白）。hover 时线场给一次带衰减的弹簧位移（幅度 8px），并加一层 8% 的阴影。

- **Sizes:** aspect 0.70; min-height 460px; padding 28px
- **States:** hover: spring impulse 8px, shadow 8%

### Source Button

**Role:** 揭示来源与次级行动

透明底、1px #d9dbd5 描边、999px 全圆角、padding 10px 20px、14px 无衬线。hover 时描边转检测蓝；聚焦时 2px 检测蓝外环、offset 4px。无填充变化。过渡 150ms。

### Parameter Input

**Role:** 参数与项目名输入

纸面底、1px #d9dbd5 描边、12px 圆角、padding 12px 16px、14px 无衬线。标签 14px 置于上方 8px。聚焦时 2px 检测蓝外环、offset 2px，不改变盒子尺寸。越界时描边转信号红。

### Studio Nav

**Role:** 顶部导航

纸面底、底部 1px #d9dbd5 描边、水平内边距 24px、垂直 20px。左侧字标用衬线 24px，右侧链接 14px 无衬线加下划线（offset 4px）。无阴影、无背景变化。

### Annotation Footer

**Role:** 作品注释与参数条

顶部 1px #d9dbd5 描边、padding 24px、12px 无衬线、字色 #686b64。左右两端对齐摆放注释与「一条路径，四档线宽」式的说明。参数值用等宽字体，与说明之间用 16px 间距分隔。

## Do's and Don'ts

### Do

- 线段只有四档宽度
- 线场尊重 prefers-reduced-motion
- 卡片圆角固定 17px
- 三种字体各司其职：衬线、无衬线、等宽
- 卡片底色三选一，不在同一屏重复
- 交互位移用带衰减的弹簧

### Don't

- 不要用连续线宽或渐变线
- 不要把线场裁切成非原比例
- 不要在同一卡片混两种底色
- 不要用大幅位移或旋转
- 不要把检测蓝用作填充
- 不要在减少动效模式下仍漂移

## Surfaces

| Level | Name | Value | Purpose |
|---|---|---|---|
| 0 | Paper | `#fafaf8` | 页面画布 |
| 1 | Pale Card | `#eeeeeb` | 浅色线场 |
| 2 | Electric Blue | `#2152e7` | 高对比线场 |
| 3 | Night Field | `#111212` | 深色线场 |

## Elevation

- **None:** `none — line fields carry their own depth`
- **Card hover:** `0 12px 32px rgba(32,34,32,0.08)`

## Imagery

图像即线场：所有视觉由四档竖线构成，不允许位图与插画。允许把真实标记（logo、字形）采样后重建为线场。不使用摄影作为主体，最多作为线场的采样来源。

## Layout

上限 1280px、容器内边距 24px，区块间距 96px。作品以卡片阵列排布，卡片固定宽高比 0.70、间距 24px。标题区左对齐，注释在区块底部两端对齐。线场画布必须与容器同宽高，不做裁切。

## Agent Prompt Guide

### Implementation Contract

- 以用户请求中的页面、用户任务和真实内容为依据，只实施指定范围；标明缺失的业务信息，不编造数据或能力。
- 先检查现有项目、技术栈与组件；沿用项目结构、路由和依赖，复用已有组件，不重建未要求的页面或功能。
- 沿用项目断点，调整窄屏与桌面的网格和留白；保留信息层级，避免意外横向溢出。
- 对本次涉及的交互，处理键盘焦点与减少动态效果；补齐适用的禁用、加载、空内容与错误状态。
- 完成后按项目现有脚本检查，仅报告实际运行的测试与视觉检查，并列出未验证项。

QUICK COLOR REFERENCE:

- text: `#202220`
- background: `#fafaf8`
- card: `#eeeeeb`
- accent: `#2152e7`
- detection: `#267dff`
- alert: `#ec353e`

EXAMPLE COMPONENT PROMPTS:

1. 做一个量化线场卡片：17px 圆角、内边距 28px、宽高比 0.70、最小高度 460px、overflow hidden，底色 #eeeeeb。内部画布用四档竖线（1px、2px、3px、4px）按亮度量化绘制，线色 #202220。卡片顶部 14px/500 标签，底部 36px 衬线标题（行高 1.0、字距 -0.02em）与一个透明全圆角按钮（1px #d9dbd5 描边，hover 描边转 #267dff）。

## Similar Brands

- **Editorial** — 同样用衬线做大字、留白做节奏，但那边没有生成式机制
- **Generative Art** — 同属生成式，但那边的规则由随机性驱动

## Quick Start

```css

:root {
  /* Colors */
  --color-paper: #fafaf8;
  --color-ink: #202220;
  --color-pale-card: #eeeeeb;
  --color-electric-blue: #2152e7;
  --color-detection-blue: #267dff;
  --color-signal-red: #ec353e;
  --color-night-field: #111212;

  /* Typography — Font Families */
  --font-serif: 'Instrument Serif', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-sans: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;

  /* Typography — Scale */
  --text-display: 60px;
  --leading-display: 1.02;
  --tracking-display: -0.02em;
  --text-heading-lg: 48px;
  --leading-heading-lg: 1.05;
  --text-heading: 32px;
  --leading-heading: 1.1;
  --text-body: 14px;
  --leading-body: 1.6;
  --text-body-sm: 13px;
  --leading-body-sm: 1.55;
  --text-label: 12px;
  --leading-label: 1.4;
  --tracking-label: 0.08em;
  --text-coordinate: 11px;
  --leading-coordinate: 1.4;
  --tracking-coordinate: 0.04em;

  /* Typography — Weights */
  --font-weight-regular: 400;
  --font-weight-medium: 500;

  /* Spacing */
  --spacing-unit: 8px;
  --spacing-8: 8px;
  --spacing-16: 16px;
  --spacing-24: 24px;
  --spacing-28: 28px;
  --spacing-48: 48px;
  --spacing-56: 56px;
  --spacing-64: 64px;
  --spacing-96: 96px;
  --spacing-112: 112px;

  /* Layout */
  --page-max-width: 1280px;
  --section-gap: 96px;
  --card-padding: 28px;
  --element-gap: 16px;
  --density: comfortable;

  /* Border Radius */
  --radius-cards: 17px;
  --radius-buttons: 999px;
  --radius-inputs: 12px;

  /* Surfaces */
  --surface-paper: #fafaf8;
  --surface-pale-card: #eeeeeb;
  --surface-electric-blue: #2152e7;
  --surface-night-field: #111212;
}

```
