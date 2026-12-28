# 长期项目里程碑

适合已有可信 Git 历史、确定交付范围且允许保留本地证据的项目。使用前先查项目约定和权限。新项目先按 project-creation 检查目标、跑通首项需求。接手时用 project-intelligence 核对模块、锁文件和消费者。没有 Git 时按项目现有记录进行人工验收，保留版本未知项。只要计划时不写文件。

## 约定任务与修订

1. 列出本次交付项、完整前置依赖、失败条件、必测环境和证据有效天数。对照旧项目时先固定必须保留的行为。提前制定[验收计划](evidence.md)，示例是一项名为 `stock` 的 Node 验收，最低两例。
2. 选定实际项目根或模块根 `$project`，按模块列出文件 `$files`，仓库根公共输入可另传 `--shared`。前后两次传入同一清单。不要把凭据、报告和交接本身加入源码清单。用项目允许且已被 Git 忽略的独立目录保存本地记录。已有记录保留，按次新建。
3. 先核对工作区，排除混入的不相关改动。变更后用 baseline.py 采集新基线，比较结果中的 `revision` 作为本轮修订。按原定计划执行，结束后再次对照。分支、代码、公共输入、Git 状态或约定发生变化，先调查再重验，不能重写旧结果来消除差异。

在技能库根执行，示例只读输出。`$record` 为项目内基线 JSON 的实际路径。`$files` 示例为 `@("stock.mjs", "test.mjs", "package.json")`。前一条输出经核对后在允许留存的位置另存为基线，再执行第二条。

```powershell
$base = ".\skills\project-continuity\scripts\baseline.py"
py -3 -I -B -X utf8 $base $project @files
py -3 -I -B -X utf8 $base $project @files --previous $record
```

## 输入格式

任务表沿用[规划与交接](../../project-planning/references/handoff.md)。所有任务都要分配 `checks`，覆盖计划全部编号。所有任务均为本次必交项。未完成的任务保留 active、todo 或 blocked。示例中的 R 是实际代码修订，P 是执行前冻结的计划摘要，H 是原始 JUnit 报告摘要。三者均用 64 个小写十六进制字符表示，时间为示意值。

```json
{"inventory":{"state":"verified","needs":[],"files":["stock.mjs","test.mjs","package.json"],"checks":["stock"],"evidence":"job-42","verified_revision":"R","verified_policy_sha256":"P","verified_at":"2026-01-01T10:05:30Z"}}
```

计划使用原有格式。仅按预先确定的验收范围填入修订。

```json
{"revision":"R","checks":{"stock":{"kind":"node","source":"junit","minimum":2}}}
```

### v4.0.1 起需要先保存计划摘要

在执行测试之前，用待办任务表和约定计划运行下列命令。任务尚未验证时用 active 或 todo，无需提前填完成时间和结果。计划 revision 可以暂填 pending。

```powershell
$tool = ".\skills\project-acceptance\scripts\milestone.py"
$approved = py -3 -I -B -X utf8 $tool --freeze $tasks $plan --max-age-days 7
if ($LASTEXITCODE -ne 0) { throw "冻结失败" }
```

将输出保存到独立可信的项目审批记录。验收时从该处取得 $approved，禁止用待验资料现场重算。摘要约束任务编号、前置依赖、文件、检查映射、可选的 requirements 和 decisions 版本列表、规则和天数。任务进度可变，代码修订单独对照现场。验收标准调整时保留旧摘要、变更依据和新摘要，重验受影响项目。历史记录没有预存摘要时，只能标为人工复核，不能补造历史证据。工具不提供签名或外部存证。

### v5.0.1 起将验证记录与计划绑定

1. 开始测试前从独立记录取得本轮 `$approved`。将它随测试任务传递，在产出每个 JUnit 或 summary 结果时写入该项的 `policy_sha256`，同时记录实际执行时间 `executed_at`。
2. 任务验证完成时，将实际使用的同一摘要写入 `verified_policy_sha256`。尚未验证的任务无需此字段。任务和报告分别核对，任何一方缺失或不符都不能通过。
3. 范围变化导致摘要改变时，按新计划重新执行该里程碑的全部必验项。旧结果与旧任务记录保留原件，不给历史记录补填新摘要。仅需人工复核旧报告时使用独立验收流程。相同计划再次冻结会得到相同摘要，仍需按修订、时效和原始执行记录核实本次运行。

JUnit 还须增加 `report_sha256`，用 `(Get-FileHash -LiteralPath $xml -Algorithm SHA256).Hash.ToLowerInvariant()` 对测试原始文件取值。保留原始进程退出码，不能重新导出 XML 后套用旧摘要。summary 使用 passed、failed、skipped 及真实来源和时间，实际命令失败须如实记入失败数。严格结果表交给 milestone.py，独立 assess.py 仍使用原有格式。

```json
{"revision":"R","checks":{"stock":{"kind":"node","evidence":"job-42","exit_code":0,"policy_sha256":"P","executed_at":"2026-01-01T10:05:00Z","report_sha256":"H"}}}
```

```powershell
py -3 -I -B -X utf8 .\skills\project-acceptance\scripts\milestone.py $project $record $tasks $plan $results --files @files --max-age-days 7 --policy-sha256 $approved --junit stock $xml
```

## 交付与续做

- 退出 0 且外层 `ok` 为真才表示本次列出的条件通过。退出 1 时按 `blockers` 复核工作区、任务、修订、时间或检查结果。即便内层报告合格，过期或工作区变化仍会阻断。退出 2 时核查输入路径、摘要、证据格式、任务映射和 Git 可用性。
- 结果的摘要不符会在 `blockers` 中标出 `evidence_policy`，检查编号见 `evidence_issues`。已验任务摘要不符时，`progress.recheck_reasons` 标出 `policy`，下游按依赖重新核对。
- 使用当前修订和实际结论更新项目交接，列清差异、未验证环境与下一步。任务依据和原始记录留在项目。恢复时先查状态和旧证据，再更新已变化的部分。严格验收对同批修订统一核对，变更后重做相关验证，禁止无依据沿用旧结果。
- 工具会在核对前后读取已授权文件和 Git 状态，不执行项目测试、生成提交或部署。只在信任仓库和 Git 配置时使用。它不能证明输入材料的来源、业务范围完整性、未选文件的内容或外部环境，不能防止材料和摘要被同时改写。仍需对照实际流水线和需求。
