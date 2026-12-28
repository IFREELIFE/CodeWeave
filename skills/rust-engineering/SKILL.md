---
name: rust-engineering
description: 实现 Rust 库、CLI 和异步服务，解决借用与生命周期、Tokio 取消安全、工作区 feature 和性能问题。
---

# Rust 与 Cargo 开发

查清 toolchain、MSRV、edition、锁文件和目标 feature 组合。先核实 build.rs 和过程宏。对选定包执行项目约定的 fmt、check、Clippy 与测试，区分默认和部署特性。

先缩短借用或拆分字段，再决定是否需要拥有值。检查字节边界、溢出和错误后的状态。逐处说明 unsafe 前提。异步代码核对锁、取消时的消息所有权和关停顺序。

涉及 Tokio、Axum、FFI 或构建与性能细节时查[服务与运行时](references/framework.md)。
