# Node.js 与 TypeScript 边界验证

## JS 包和服务

沿 package.json 的 type、exports 条件和扩展名定位实际入口。Express 中在成功和失败路径分别检查响应只结束一次、异步错误被当前版本的中间件接住、客户端断开后资源得到清理。流式写入验证背压和提前断流。服务端定时器、连接池和监听器要能在测试后退出。

在隔离消费目录安装项目自产的已审核包，按声明的支持范围分别用 node --input-type=module 和 CommonJS 消费，验证公开子路径、缺失子路径和声明文件。不将源码别名或工作区软链接当成发布成功。

## TS 消费端

参考库内 `tests/labs/contract.test.mjs`，用回环服务分别返回正常数据、形状合法的 HTTP 503 和类型错误的 HTTP 200。先核对状态，再处理 JSON。限定时间，测试结束时等待服务关闭。

核对实际 tsconfig 的 extends、模块解析和 project references。类型问题先看 tsc --showConfig，必要时针对最小样例查看 --traceResolution。Vite 转译与 vue-tsc 类型检查分别执行。

把接口 JSON 当作 unknown。验证类型、可选性、精度和枚举后构造业务值，错误分支也要校验。用穷尽 switch 处理状态。对读请求分别控制新旧 Promise 的完成顺序，迟到的成功和失败都不得覆盖新页面。写请求遇到响应丢失时用原业务键核实，不能换键自动重发。
## 先定位运行时

检查 packageManager、engines、锁文件、workspace、type、exports 和实际加载入口。区分 bundler、Node 和浏览器解析。核对 TypeScript 的 target、lib、moduleResolution、路径映射与输出目录。路径别名通过类型检查后仍需实际加载。发布双格式包时分别在干净消费目录验证 import、require 和声明文件，不用仓库源码代替产物。

## 让错误在边界暴露

- 网络和存储值先视为 unknown，校验对象、字段、可空性、数值范围和单位，再转换成判别联合。区分缺省、null、空串、0 和 false。大整数 ID 用契约约定的字符串保真，避免用断言掩盖精度或缺字段问题。
- 对可能过期的请求区分取消与忽略迟到响应，清理定时器、订阅和监听器。批量任务限制并发，明确遇错停止还是收集部分结果。Promise.all 提前失败不会自动取消其他写入。重试只用于可安全重复的操作。Node 流尊重背压与异常传播。
- JS 项目沿用既有 JSDoc 或类型检查设置。增量迁移时先在边界定义类型，通过穷尽检查防止新增状态漏分支。不要整仓关闭 strict 或用 any 让编译通过。

## 复验

从项目脚本选 lint、类型检查、测试和生产构建，逐项记结果。类型检查可用本地 `tsc --noEmit -p tsconfig.json`，项目引用用原有构建命令。实际运行编译后的模块，测试非预期 JSON、Unicode 文本、并发乱序、超时及失败退出。仅转译成功不代表类型检查通过。
