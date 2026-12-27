---
name: vue-engineering
description: 实现 Vue 单文件组件、组合式逻辑、Pinia 状态、Vue Router 路由及 Vite 构建。视觉方案使用 UI 设计，纯浏览器规范交给 Web 指南。
---

# Vue 应用开发

涉及框架或运行时边界时按需查阅[Vue 3、Pinia 和路由协作](references/framework.md)。

## 读清数据归属

类型检查优先沿用项目命令和实际 tsconfig，例如 `vue-tsc -p tsconfig.app.json --noEmit`。直接传文件名可能绕过项目配置，出现工具内部错误时先对照项目模式复现，再考虑工具版本。

沿用已有 Vue 版本、API 风格、渲染方式和路由布局。新 Vue 3 模块优先考虑 script setup。先列出路由参数、组件输入输出、派生值、共享状态和服务器状态各自唯一来源。受控字段通过 props 和 emits 或既有 v-model 契约同步。避免子组件改写传入对象，列表用稳定业务键。

- 展示派生值用 computed，副作用明确 watch 的来源与清理时机。参数变化时终止旧请求并检查响应身份，迟到的失败也不能覆盖新状态。组合式函数清理订阅和计时器。跨组件共享再用 Pinia，解构响应式状态用 storeToRefs，重试与重复提交要验证副作用次数。
- 区分加载、空、错误、权限不足和成功。导航守卫处理未决和重定向循环，服务端仍校验权限。深链接刷新核对 history 回退和 base。SSR 按请求创建 store，检查 hydration 与浏览器专属 API。Vite 注入客户端的变量不能存密钥。
- 用角色、名称或可见文本驱动表单、键盘和按钮，等待 nextTick 与真实异步完成。断言 DOM、路由和状态，覆盖后退、快速切换、空值、失败再试。模拟 DOM 无法证明布局、焦点和真实浏览器兼容。分别运行本地 vue-tsc 类型检查、组件测试与生产打包，在部署基路径复核资源请求。
