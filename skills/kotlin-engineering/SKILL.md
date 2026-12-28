---
name: kotlin-engineering
description: 开发 Kotlin JVM、Android 和 Compose 应用，处理 Gradle、协程取消、Flow、生命周期、互操作和离线状态。仅出现 Gradle Kotlin DSL 不能判定使用本技能。
---

# Kotlin 与协程开发

先用源码、插件与 source set 区分 JVM、Android 和多平台。核对编译目标及构建变体。可变状态用不可变快照发布，避免在可能重试的更新回调中产生外部副作用。

Job 归属明确，保留取消信号，区分协程退出与底层调用停止。Android 的设备验证与 JVM 测试分开记录。

涉及 Flow、Compose、Android 设备或离线恢复时查[协程与生命周期](references/framework.md)。
