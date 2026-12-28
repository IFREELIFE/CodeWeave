# Rust 桌面验证

从仓库根运行 `python scripts/gui_lab.py`，可以重复传 `--only egui`、`--only tauri`、`--only iced` 或 `--only slint`。在 Windows 图形会话下准备好 WebView2、Rust、MSVC 工具链、Node 与 pnpm。先在独立副本的 tests/gui 和 tests/desktop 用 cargo fetch --locked 准备本机依赖，tauri 下用 pnpm install --frozen-lockfile --ignore-scripts 准备缓存。脚本只离线构建，使用临时源码副本和本机可信构建缓存，可通过 --cache 指定独立目录。

| 入口 | 自动验证 | 仍须人工确认 |
|---|---|---|
| egui / eframe | 真实帧、工作线程、指针键盘、12 组主题/宽度/缩放下的文本裁切、隐藏原生窗口 | 字体回退、输入法、屏幕阅读器 |
| Tauri + Vue | 隐藏 WebView 填表、点击、错误重试和 Rust IPC | 安装包、签名、升级 |
| iced | 更新消息、构造视图、重试 | 窗口事件和实际绘制 |
| Slint | 实例化组件、触发回调、验证结果 | 原生窗口、焦点、布局 |

构建脚本从锁定的 Vue 包和本地源码生成资源与图标。Tauri 仅在 --smoke 模式处理完成回调。运行器同时要求进程成功和明确的通过信息。常规模式不传 --smoke。
