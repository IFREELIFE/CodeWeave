---
name: javascript-typescript
description: 编写和重构 JavaScript、TypeScript、Node.js 模块，处理类型收窄、运行时验证、模块解析、异步取消和包导出。浏览器界面或 Vue 组件按需配合对应技能。
---

# JavaScript 与 TypeScript 工程

异步去重先画出调用、登记、启动、完成和清理的顺序。检查执行用户回调时能否重入、返回值身份是否保留，以及清理链本身失败时由谁接收错误。

先对照 type、exports、目标运行时和 tsconfig。路径别名通过类型检查后还要验证构建产物能被实际消费者加载。沿用 strict 设置。

接口数据先作 unknown，区分缺省、null、0 和 false。明确取消、过期和失败的不同语义，回收订阅与定时器。并行写入逐项核对副作用。

涉及 Node 流、异步时序、发布或类型边界时查[运行时与类型验证](references/framework.md)。
