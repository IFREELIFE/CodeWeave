---
name: rust-engineering
description: 实现 Rust 库、CLI、异步服务和桌面 GUI（egui/eframe、iced、Slint、Tauri），解决借用与生命周期、Tokio 取消安全、工作区 feature 和性能问题。
---

# Rust 与 Cargo 开发

桌面交互先把任务事件和 UI 状态更新分离。逐条检查事件所属任务、当前阶段、允许的状态变化和关闭后的晚到消息。为纯状态逻辑保留无需启动窗口的测试入口。

查清 toolchain、MSRV、edition、锁文件和目标 feature 组合。先核实 build.rs 和过程宏。对选定包执行项目约定的 fmt、check、Clippy 与测试，区分默认和部署特性。

先缩短借用或拆分字段，再决定是否需要拥有值。检查字节边界、溢出和错误后的状态。逐处说明 unsafe 前提。异步代码核对锁、取消时的消息所有权和关停顺序。

涉及 Tokio、Axum、FFI 或构建与性能细节时查[服务与运行时](references/framework.md)。
桌面项目先读[Rust GUI 开发](references/gui.md)，核对窗口、渲染、线程通信、DPI 和打包。按需组合 UI 设计，Tauri 再核对 WebView 和前端契约。
