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

状态管理的源码读起来绕，是因为它把"发现变化"和"处理变化"拆在了两个线程上。按观察、标脏、重渲染三段读，主线就清楚了。

## 一、观察：装饰器只是登记

`@State` 在编译期被展开成对被观察变量的包装，运行时落到 `ObservedPropertySimplePU`：

```ts
let count: number = 0;
// @State count: number = 0; 编译后大致等价于
const count = new ObservedPropertySimplePU(0, this, "count");
```

关键点在于构造时把"宿主 + 属性名"一起传了进去，后续任何一次 `set` 都能反查到该刷新哪个组件。

### 读取时记录依赖

组件 `build` 期间读取状态，会把当前组件登记进该状态的依赖表。这也是为什么在 `build` 之外读状态不会建立依赖。

## 二、标脏：一次 set 只做两件事

1. 比较新旧值，相同则直接返回；
2. 通知依赖表里的组件标记为 `dirty`。

真正触发刷新的是下一帧的 VSync，而不是 `set` 本身。

| 阶段 | 所在线程 | 典型耗时 |
| --- | --- | --- |
| 观察与标脏 | UI 线程 | < 0.1ms |
| 重渲染 | UI 线程 | 0.5 ~ 8ms |
| 合成上屏 | Render 线程 | 1 帧内 |

!!! note "常见误区"
    连续多次 `set` 不会触发多次刷新，标脏是幂等的。

## 三、重渲染：按组件粒度收敛

刷新从最近的脏节点开始，逐级向上找可复用的父节点，只重建受影响的最小子树。这就是"状态放在哪一层"会显著影响性能的原因。

下一篇看跨进程通信：[IPC 机制概览](../04-ipc-overview.md)。
