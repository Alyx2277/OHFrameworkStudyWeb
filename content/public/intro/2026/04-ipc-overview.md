---
title: OpenHarmony IPC 机制概览
date: 2026-03-08
author: 李四
tags: [分布式, 源码分析]
summary: 从 proxy-stub 到软总线，一次跨进程调用到底走了哪几层。
---

OpenHarmony 的 IPC 分两层：同一设备内是 Binder 驱动的 proxy-stub，跨设备则交给分布式软总线。二者对上层暴露的接口形态一致。

## 一次调用的路径

```text
Client
  └─ Proxy  ──write──▶  Binder 驱动  ──read──▶  Stub
                                                  └─ 业务实现
```

- **Proxy**：把方法调用序列化成 `MessageParcel`；
- **Binder 驱动**：单设备内的内核态转发；
- **Stub**：反序列化后分发到 `OnRemoteRequest` 的具体分支。

## 跨设备时多了什么

跨设备时，Binder 换成了软总线通道，中间的设备发现、认证、组网各占一段时间，因此首次调用明显慢于同设备调用。

| 场景 | 量级 |
| --- | --- |
| 同设备 IPC | 微秒级 |
| 跨设备首次调用 | 百毫秒级 |
| 跨设备稳定通道 | 毫秒级 |

!!! warning "排查建议"
    跨设备接口超时先看组网是否完成，再怀疑业务实现。
