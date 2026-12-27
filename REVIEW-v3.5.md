# v3.5.0 本地评审与复跑指南

2026-12-28 · 基线为 v3.0.0（`b06266e`）。各阶段以独立本地提交保存，见[更新记录](CHANGELOG.md)。早期能力和演练见[v3.0 评审](REVIEW-v3.md)。

## 结论

本地验收通过。个人技能由 33 个增至 34 个。新增[项目综合验收](skills/project-acceptance/SKILL.md)，将计划、当前修订、实际运行结果和交付缺口对应起来。已有项目可按模块接手，续做时核对任务依赖和文件变动，交付前按用户能观察到的行为验收。项目资料和进度保留在项目允许的位置。

例如“按上次交接继续改库存，提交失败后允许重试。验收当前版本，确认不会重复扣减，列出未验环境，不要部署”。先找受影响的前后端模块，复核交接，再验证重试前后库存和业务凭据。前端看到成功提示还不够，要查实际写入次数。

## 逐版变化

| 阶段 | 主要改进 | 核对结果 |
|---|---|---|
| 3.0.1 · `4cf4aae` | 修复联网限制、否定点名、参考与目标语言混用、局部文案范围、交接自报变更 | 新增候选检查在旧版出现 13 个失败，修正后 238 项通过。首次保存基线仍能发现同目录其他新文件 |
| 3.1.0 · `1d1cd4b` | 按模块展示技术栈和有限脚本名，按任务依赖核对进度 | 变动传播给相关下游。证据不足及整体状态未知时保留复核 |
| 3.2.0 · `5e181f2` | 七个技术方向新增六份框架指南，JS 和 TS 共用入口。固定 Node 依赖，加强类型、运行和异步验证 | 独立复核发现遗漏的基线文件可能放行，补充两次都覆盖的文件集合。多语言样例通过 |
| 3.3.0 · `1bfe9d0` | 贯通 Vue、HTTP、FastAPI、SQLite | 浏览器首次运行暴露 Vite 库模式残留 `process.env.NODE_ENV`。修复后 Chrome 与 Edge 均通过 |
| 3.4.0 · `80ba87b` | 对照重构前后依赖、禁止路径和明确批准的行为变化 | [重构测试](tests/test_refactor.py)覆盖 2500 节点长链、循环、移除提供方、预期变更落空和额外变化 |
| 3.5.0 | 增加按版本验收、JUnit 核对和本地工程复跑入口 | 真实 Node 测试显示，收尾钩子或父用例失败时子用例可能全部成功。现核对进程退出码，并拒绝跳过、缺项、版本不匹配、计数冲突和未知结果格式 |

## 验证证据

- **入口与候选**　34 个技能各有一条主流程。94 项正例、72 项排除、34 项点名、68 项有序组合，共 268 项。组合核对完整返回顺序。固定场景的成绩不代表任意自然语言请求的准确率。
- **离线回归**　131 项主测试和 6 项 Agent Reach 模拟测试通过。[验收回归](tests/test_acceptance.py)覆盖真实 Node 报告、进程失败、XML 结构、异常输入、输出隐私和副本漂移。回归与候选检查有重叠，分开统计。
- **工程验收**　四项均通过。Node 运行 [3 个 TS 契约用例](tests/labs/contract.test.mjs)，另三项分别为[多语言构建与运行](tests/labs/run.py)、[Chrome 和 Edge 各一次浏览器流程](tests/labs/browser_check.py)。这次演练输入摘要为 `dd561bfa68ddbc7d815c5827b559cf3537691e47c64abde9c58ecb38603755cc`，只涵盖演练目录顶层文件，换行按 LF 计算。
- **多语言范围**　Java、Kotlin/JVM、Rust、Python、JS 分别产出库存结果，交给编译后的 TS 客户端。另跑 Cargo 测试与 Clippy、Vue 类型检查、Vite 构建、Pinia 和路由交互。各实现通过进程传值对照。真实浏览器的后端是 Python。
- **库存结果**　两个浏览器中，初始库存 5，首次出库 4 已提交，将成功响应替换为 503。同一请求重试后仍余 1，仅一笔凭据。相同键改数量返回 409，非法值返回 422。超库存请求被拒绝后取走最后 1 件，刷新仍为 0，最终两笔凭据。检查了键盘和 360、1280 像素宽度。另有[三项数据库回归](tests/test_store.py)覆盖并发竞争、同键重放和第二次写入中止后的事务回滚。

## 复跑工程验收

先按[工具记录](vendor/TOOLS.md)核对本地工具和依赖来源，设置当前终端的 `JAVA_HOME` 和 `KOTLIN_HOME`，后者指向含 `lib` 的编译器目录。使用已准备好依赖的 Python，确认 pnpm 与 Cargo 离线缓存可用。运行目录为技能库根。仅在可信的独立副本中执行，脚本会调用编译器、测试器、浏览器和回环服务。

```powershell
$lab = Join-Path ([IO.Path]::GetTempPath()) ("myskills-" + [guid]::NewGuid().ToString("N"))
Copy-Item -LiteralPath .\tests\labs -Destination $lab -Recurse -ErrorAction Stop
Push-Location -LiteralPath $lab
try {
    pnpm install --offline --frozen-lockfile --ignore-scripts
    if ($LASTEXITCODE) { throw "离线依赖准备失败" }
} finally {
    Pop-Location
}
py -3 -I -B -X utf8 scripts\accept-labs.py $lab --java-home $env:JAVA_HOME --kotlin-home $env:KOTLIN_HOME
if ($LASTEXITCODE) { throw "工程验收未通过" }
```

[复跑脚本](scripts/accept-labs.py)要求库外副本只含演练文件和 `node_modules`，执行前后对照库内文件。若失败，按输出项单独复跑，保留本次的真实退出码和环境。该脚本使用临时报告，复跑完成后可清理自己新建的副本。常规体检与回归命令见[维护入口](README.md#维护入口)。

## 使用边界与恢复

- 旧版基线可能按目录合并未跟踪文件。仅状态变化也先查明细。[交接核对](skills/project-planning/references/handoff.md)中的 `missing_coverage` 提示未纳入两次摘要的文件。补证前不要宣称相关任务已复验。
- [验收工具](skills/project-acceptance/scripts/assess.py)只读取指定材料。先冻结必验项，再按[证据格式](skills/project-acceptance/references/evidence.md)对照。版本、报告来源和任务记录仍需人工或项目流水线核实。自定义 JUnit 扩展可能需单独核对。
- 这里使用本地合成项目、无头 Chrome 与 Edge（均为 Chromium）、临时 SQLite 和本机服务。未实测 Android 真机、其他浏览器内核、外部数据库集群、生产流量、容器集群或线上发布。框架指南的覆盖面大于本轮实跑范围。接入真实业务仓库后按其构建、设备和部署环境另行验收。
- 若要复查旧版，先在独立副本查看表中提交及匹配的依赖记录，保护当前工作区。Git 只保存库文件，编译器、浏览器、工具运行目录和全局配置独立维护。
