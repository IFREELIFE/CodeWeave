---
name: kotlin-engineering
description: 开发 Kotlin JVM、Android 和 Compose 应用，处理 Gradle、协程取消、Flow、生命周期、互操作和离线状态。仅出现 Gradle Kotlin DSL 不能判定使用本技能。
---

# Kotlin 与协程开发

涉及框架或运行时边界时按需查阅[Kotlin 协程、Flow 与 Android 界面](references/framework.md)。

## 确认目标

以 Gradle 插件、source set 和实际源码判断 JVM、Android 或多平台。检查 Kotlin、AGP、Gradle、JDK、Compose 编译器与 jvmTarget。区分 debug、release 和产品风味。先核对可用任务，再构建目标模块。Kotlin DSL 的构建文件不能代替业务语言证据。

## 状态与并发

- 在 Java 互操作和反序列化边界处理平台类型、可空字段与默认值。领域状态用密封类型表示加载、内容、空与失败，避免多个互相矛盾的标志。用不可变快照更新 StateFlow，核对相等性和并发更新。不要在可重试的 update 回调内做外部写入。
- 把 Job 的所有权交给发起者或生命周期明确的 scope。明确普通失败是否应取消同级任务。不要吞掉 CancellationException，finally 释放资源。阻塞调用注入合适调度器，区分协程取消与底层操作终止。互斥区只做必要状态变更。
- Android 核对 ViewModel、导航栈与界面销毁的边界。区分可重放状态和一次性事件。按生命周期收集，Compose 明确 effect 键、列表键和需要保存的输入。进程重建时从持久层或 SavedStateHandle 恢复，重建不能重复提交订单。

## 验证

对现有的 AndroidJUnitRunner 原始报告，可用 delivery-pipeline 的 runtime_evidence.py 核对每个测试启动、结束、总数和最终状态。另查设备与应用构建身份，不把 JVM、模拟器和真机合并计数。被过滤或分片的测试另与预定清单对账。

用受控调度器或显式信号验证取消、快速切换、延迟响应、重复订阅和并发写入。JVM 可验业务与协程。Android 分别检查编译、lint、单元测试和设备交互，覆盖旋转、离线与重建。缺 SDK、模拟器或设备时逐项声明未验证。
