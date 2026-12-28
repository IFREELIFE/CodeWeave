# Node.js 与 TypeScript 边界验证

## JS 包和服务

沿 package.json 的 type、exports 条件和扩展名定位实际入口。Express 中在成功和失败路径分别检查响应只结束一次、异步错误被当前版本的中间件接住、客户端断开后资源得到清理。流式写入验证背压和提前断流。服务端定时器、连接池和监听器要能在测试后退出。

在隔离消费目录安装项目自产的已审核包，按声明的支持范围分别用 node --input-type=module 和 CommonJS 消费，验证公开子路径、缺失子路径和声明文件。不将源码别名或工作区软链接当成发布成功。

## TS 消费端

参考库内 `tests/labs/contract.test.mjs`，用回环服务分别返回正常数据、形状合法的 HTTP 503 和类型错误的 HTTP 200。先核对状态，再处理 JSON。限定时间，测试结束时等待服务关闭。

核对实际 tsconfig 的 extends、模块解析和 project references。类型问题先看 tsc --showConfig，必要时针对最小样例查看 --traceResolution。Vite 转译与 vue-tsc 类型检查分别执行。

把接口 JSON 当作 unknown。验证类型、可选性、精度和枚举后构造业务值，错误分支也要校验。用穷尽 switch 处理状态。对读请求分别控制新旧 Promise 的完成顺序，迟到的成功和失败都不得覆盖新页面。写请求遇到响应丢失时用原业务键核实，不能换键自动重发。
