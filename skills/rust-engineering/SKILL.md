---
name: rust-engineering
description: 实现 Rust 库、CLI 和异步服务，解决借用与生命周期、Tokio 取消安全、工作区 feature 和性能问题。
---

# Rust 与 Cargo 开发

涉及框架或运行时边界时按需查阅[Tokio 服务与 Axum 请求边界](references/framework.md)。

## 先厘清构建范围

核对 rust-toolchain、edition、MSRV、workspace resolver、目标平台、默认 feature 与锁文件。先读 build.rs、过程宏和依赖来源。缓存足够且有锁时用 `cargo check --locked --offline -p 包名`，缺缓存报告缺项。检查 `cargo tree -e features` 的传递启用。互斥后端分组构建，不盲开 all-features。

## 所有权与错误

- 借用冲突先画出读、写、移动及最后使用点。缩短借用、拆字段、用迭代器或 entry。返回临时值的引用时改为返回拥有值，或明确它借自哪个输入。避免为消除报错随意 clone、泄漏或扩大到 static。
- 库用可匹配的错误类型保留来源，应用在边界补操作上下文和退出码。区分合法缺失、无效输入、I/O 故障与任务 panic。对字节切片、非 ASCII、整数溢出、部分写入和错误后的状态加断言。涉及 unsafe 时逐处说明安全前提和调用者责任。
- Tokio 先确认任务是否需要 Send、是否跨线程。同步锁保护短操作，释放后 await。阻塞任务放入有上限的阻塞池。限定并发和通道容量，区分取消 future 与终止已启动的任务。对 select 中的中途取消检查丢消息和重复提交，关停时停止接收、排空并等待句柄。

## 验证

按工作区已有设置跑 fmt 检查、clippy、单元及文档测试。CLI 用真实进程核对 stdin、stdout、stderr、退出码。竞态用屏障或受控时间，超时必须令测试失败。性能比较固定 release 构建、输入和并行度，分开测分配、复制与等待。
