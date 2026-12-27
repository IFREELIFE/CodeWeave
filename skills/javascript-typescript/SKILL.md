---
name: javascript-typescript
description: 编写和重构 JavaScript、TypeScript、Node.js 模块，处理类型收窄、运行时验证、模块解析、异步取消和包导出。浏览器界面或 Vue 组件按需配合对应技能。
---

# JavaScript 与 TypeScript 工程

涉及框架或运行时边界时按需查阅[Node.js 与 TypeScript 边界验证](references/framework.md)。

## 先定位运行时

检查 packageManager、engines、锁文件、workspace、type、exports 和实际加载入口。区分 bundler、Node 和浏览器解析。核对 TypeScript 的 target、lib、moduleResolution、路径映射与输出目录。路径别名通过类型检查后仍需实际加载。发布双格式包时分别在干净消费目录验证 import、require 和声明文件，不用仓库源码代替产物。

## 让错误在边界暴露

- 网络和存储值先视为 unknown，校验对象、字段、可空性、数值范围和单位，再转换成判别联合。区分缺省、null、空串、0 和 false。大整数 ID 用契约约定的字符串保真，避免用断言掩盖精度或缺字段问题。
- 对可能过期的请求区分取消与忽略迟到响应，清理定时器、订阅和监听器。批量任务限制并发，明确遇错停止还是收集部分结果。Promise.all 提前失败不会自动取消其他写入。重试只用于可安全重复的操作。Node 流尊重背压与异常传播。
- JS 项目沿用既有 JSDoc 或类型检查设置。增量迁移时先在边界定义类型，通过穷尽检查防止新增状态漏分支。不要整仓关闭 strict 或用 any 让编译通过。

## 复验

从项目脚本选 lint、类型检查、测试和生产构建，逐项记结果。类型检查可用本地 `tsc --noEmit -p tsconfig.json`，项目引用用原有构建命令。实际运行编译后的模块，测试非预期 JSON、Unicode 文本、并发乱序、超时及失败退出。仅转译成功不代表类型检查通过。
