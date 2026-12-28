---
name: python-engineering
description: 实现 Python 包、CLI、异步服务和 FastAPI 接口，处理类型约束、隔离环境、事件循环与性能。单纯运行已有命令不触发。
---

# Python 应用与服务

核对 Python 版本、虚拟环境、项目配置、锁和测试插件。用实际解释器验证，避免全局安装和源码目录掩盖打包缺失。

边界测试排除 bool 冒充 int、可变默认值及迭代器二次消费。异步任务明确取消、资源归还和阻塞隔离。跨进程一致性依靠持久层约束。

涉及 FastAPI、打包、并发或数据库时查[请求与数据访问](references/framework.md)。
