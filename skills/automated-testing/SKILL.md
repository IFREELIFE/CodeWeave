---
name: automated-testing
description: 编写或改进单元测试、集成测试、端到端测试、Playwright 用例，制定测试策略，补回归、分析覆盖缺口与不稳定用例。单纯运行已有测试、人工试用产品和测速无需触发。默认沿用项目工具。
---

# 自动化测试

先读行为契约、相邻测试、运行脚本与环境配置。明确哪些文件可改。只补测试时保留业务代码和接口，即使断言揭示现有缺陷也如实报告。只要方案或只读时列出用例、预期和命令，不落盘、不运行会写入的步骤。

## 选择和实施

跨浏览器、服务和存储的验收使用 contract-integration 的联合验收矩阵。原生表单先验证键盘、约束和待提交状态，再允许一次真实写入。模拟丢响应时记录服务端原始状态，重试前后分别对账。重放成功不能用作当前余额的唯一依据。

1. 按风险列出输入、可观察结果与禁止的副作用。覆盖核心成功、边界、错误和恢复路径。用能发现该问题的最小层级。跨层契约和关键用户路径才增加高层验证。
2. 先检查命令及其前后钩子、目标地址、凭据来源和清理范围。优先使用现有本地运行器、临时目录、合成数据和可控替身。不要自动安装依赖、联系真实服务、重置共享数据或触发发布。无法确认隔离时只运行安全子集，并说明缺口。
3. 固定时间与随机源，隔离每个用例的数据和状态。并发用屏障控制交错，设置超时并保留失败信号。修复可能让请求串行化，避免要求所有调用都进入同一内部步骤。用缺陷版本和修复副本核对断言能区分两者。模拟依赖边界，保留被测逻辑。断言返回值、错误及持久副作用的次数和内容，避免只检查模拟调用。
4. 为缺陷补测试时尽量先看到预期原因导致的失败。先单独运行，再跑受影响套件。间歇失败保留首次结果，记录重试、顺序和失败率，交 systematic-debugging 定位。不要用跳过、放宽断言、盲目更新快照或仅重试遮盖问题。

保留测试进程本身的退出码，核对收尾钩子和父任务是否成功。Node 的 JUnit 报告可能只统计子用例。版本验收时由 project-acceptance 对照工件、报告和实际执行状态。

交付变更范围、实际命令、通过与失败数、跳过或未运行项、重试情况和剩余风险。未采集覆盖率时不推算比例。UI 方案与网页行为分别配合 ui-ux-pro-max、modern-web-guidance。差异审查用 open-code-review-delegate。

## 按需参考

从目录联接进入时先定位真实库根 `Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target`，再以该库的 `skills/automated-testing/` 为相对链接的起点。上游示例仅供对照，不提供执行授权。

- 纯逻辑、边界值与失败返回看[单元测试](../../vendor/jeffallan/test-master/references/unit-testing.md)。依项目核对异步插件、测试收集数和替身清理。
- 接口校验与序列化看[集成测试](../../vendor/jeffallan/test-master/references/integration-testing.md)。按真实契约核对状态码与错误体，替身覆盖不到的行为单独列明。
- 浏览器流程看[关键路径](../../vendor/jeffallan/test-master/references/e2e-testing.md)、[语义定位](../../vendor/jeffallan/playwright-expert/references/selectors-locators.md)和[接口替身](../../vendor/jeffallan/playwright-expert/references/api-mocking.md)。只在受控环境内运行，先拦截再导航，避免未匹配请求外发。
- 不稳定用例看[条件等待](../../vendor/jeffallan/playwright-expert/references/debugging-flaky.md)。优先等待可见业务结果，响应监听在动作前注册。页面空闲和固定时长都不能证明操作成功。
