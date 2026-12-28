# 项目证据格式

在对应项目内使用已有验收记录。需要机器核对时才整理下列 UTF-8 JSON。每份输入使用单一版本。编号、修订和检查类型由字母、数字、点、短横线或下划线组成。每个项目自定类型，如 chrome、edge、android-device、sqlite、simulation。不同环境分项，不能用模拟结果冒充设备实测。

## 一个两项示例

计划 plan.json

```json
{
  "revision": "build-42",
  "checks": {
    "refund": {"kind": "integration", "minimum": 3, "source": "junit"},
    "reload": {"kind": "chrome", "minimum": 1, "source": "summary"}
  }
}
```

结果 result.json

```json
{
  "revision": "build-42",
  "checks": {
    "refund": {"kind": "integration", "evidence": "job-119", "exit_code": 0},
    "reload": {"kind": "chrome", "passed": 1, "failed": 0, "skipped": 0, "evidence": "run-35"}
  }
}
```

在本技能目录执行 `py -3 -I -B -X utf8 scripts/assess.py plan.json result.json --junit refund report.xml`，输入实际文件路径。可多次传 --junit。计划中每项都必验。summary 按独立断言组或测试用例计数，不能填请求数代替通过数。evidence 使用可回查的脱敏任务号或证据定位符，工具不会读取这个字段指向的文件。验收范围以事先确认的计划为准。临时豁免单独报告，不删除失败项。

## 报告解释

Node 运行器可能只在 JUnit 尾部的统计注释中记录父任务跳过或 TODO。核对完整的 tests、pass、fail、cancelled、skipped、todo 统计和进程状态。取消、失败、跳过、待办任一非零均阻止通过。父任务不会增加叶子用例通过数。报告被重写、注释缺失时另查原生运行汇总。用例按套件、规范化文件路径、类和名称区分，不打开报告中的路径。

JUnit 项必须记录测试进程的实际整数 `exit_code`。PowerShell 在执行测试后立即读取 `$LASTEXITCODE`，不要取管道末端统计工具的状态。缺失、布尔值或非零都标为 process，阻止通过。Node 的收尾钩子失败时报告可能仍显示所有用例成功。只接受 UTF-8，兼容 Node 直接把 testcase 放在 testsuites 下的形式，无法核对的扩展格式不作为通过依据。

退出 0 表示该批所列证据符合计划。退出 1 表示版本不一致、类型不符、未声明、失败、跳过、缺项或样本不足。退出 2 表示格式、文件或计数异常。无记录或没有任何用例的报告不能通过。工具只输出编号、数量和原因，不输出原始日志。

JUnit 仅接受实际包含 testcase 的普通 testsuite 或 testsuites 结构，支持嵌套和命名空间。按用例读取 failure、error 和 skipped，核对声明的整数合计。拒绝重复身份、重试扩展、未知结果、声明冲突、DTD 和实体定义。相同用例跨分片重复时先厘清来源再按项目规范整理。没有兼容报告时按真实结果整理 summary 并说明人工核对范围。输入限普通独立文件，JSON 各 1 MiB，XML 8 MiB。

套件和用例的属性采用[解析器](../scripts/assess.py)所列的明确集合。遇到 `success="false"`、用例级 `failures="1"` 或未支持的附加属性会拒绝整份报告。不要为通过核对而删除属性。先核对原始工具的格式和状态，再按上文使用 summary 或补充对应的解析测试。

核对报告与被测工件来源，尤其是复用缓存、工作区有改动或重跑单项时。revision 来自调用方，脚本不能证明报告由该工件产生，也不判断证据描述是否真实。未在计划内的现场、性能、真实多实例和生产环境单独列出。
同一次验收的每一项使用独立证据定位符。同一作业可加真实的步骤和环境后缀。若一份报告同时覆盖多个任务，将这些任务映射到同一个检查编号。相同路径、字节完全相同的 XML 或重复定位符会阻断验收。不同环境意外生成相同 XML 时另取可核对来源的结果，不能靠重命名或改写报告过关。kind 为 node、nodejs、node.js 时必须提供完整的 Node 原生统计，其他 JUnit 一旦有部分统计也须完整。
