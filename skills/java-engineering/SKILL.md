---
name: java-engineering
description: 实现和维护 Java、Spring Boot 服务，处理事务边界、JVM 并发与 Maven 或 Gradle 构建。服务选型和抽象架构由后端架构负责。
---

# Java 工程开发

核对目标模块、JDK、编译 release、BOM 与 Wrapper 来源。只用可信构建，优先模块加依赖。遇到版本问题先区分编译、构建进程和部署用的 JDK。

服务写入要追到真实代理入口、事务边界和受影响行数。失败后换连接读回，区分内存、装配和持久层结论。并发争用核对成功数、余额与流水。

涉及 Spring、JVM、构建冲突或数据库时查[构建、事务与持久层](references/framework.md)。
