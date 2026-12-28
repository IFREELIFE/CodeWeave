---
name: project-intelligence
description: 接手已有项目，识别技术栈、工作区、模块结构、入口、构建与测试方式，梳理真实调用关系。适用于多语言仓库和只读项目分析。简单改动、技术选型问答和从空目录创建工程无需全库扫描。
---

# 项目识别与接手

从实际调用方还原输入约束与可观察行为。有多个调用方时优先对照两条不同路径。分别追踪缺失值、显式空值和重复数据，记录读取顺序及对象是否可重复消费。改动前后用同一条调用验证兼容性。

依赖图包含可能在特定平台或开发模式才生效的边。Cargo 仅对显式成员和直接工作区路径做继承解析，通配成员、排除项、源替换另查。Gradle 支持具名 path，Poetry 依赖组与 uv 多来源路径按可能依赖列出，具体生效项仍需核对构建参数。

先核对用户指定的项目根目录、工作区约定和只读范围。读取相关的项目说明，区分现有实现、预期设计和旧文档。已有项目延续原技术栈。为接手而识别时，仅检查本次需要的模块。

## 静态盘点

将 `$project` 设为实际项目目录。通过目录联接进入时用下列命令，独立副本将 `$lib` 设为实际库根。需要 Python 3.11+。

```powershell
$lib = Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target
py -3 -I -B -X utf8 (Join-Path $lib 'skills\project-intelligence\scripts\inspect_project.py') $project
```

[本地识别脚本](scripts/inspect_project.py)只输出 JSON，按最近的构建清单归属源文件。根节点可能只有工作区配置。检查 warnings 和 skipped_links_or_special，报告扫描范围缺口。隐藏目录、依赖目录、常见构建产物和链接默认跳过。大型仓库按子目录补查，缺少解释器时直接核对必要文件。不要执行仓库脚本、加载项目包、收集环境变量、读取凭据或把项目文件发送给外部服务。版本证据冲突时标为未知，列出冲突的文件与约束，不自行选择版本。

- 对照[清单与版本线索](../../vendor/awesome-copilot/stack-detection.md)核实声明约束和锁定版本。区分工具链版本与实际安装版本。Gradle Kotlin DSL 不能单独证明业务使用 Kotlin。检查源集、插件与 Android 清单，区分 JVM、Android 和混合模块。
- 结合工作区成员和入口判断 Rust 包、Python 项目和辅助脚本。对 JS、TS、Vue 检查实际源码、组件脚本语言、依赖、路径别名与构建配置。仅有 package.json、测试依赖或配置脚本时保留未知。
- 查[调用链和测试问题清单](../../vendor/awesome-copilot/inquiry-checkpoints.md)时按需挑选。相对链接从真实库根的 `skills/project-intelligence/` 解析。上游文件名仅作参考，不要求创建文档。

## 给出能复核的结论

[模块依赖分析](scripts/module_graph.py)只使用扫描期间已读的清单。`dependencies.graph` 的方向为使用方到提供方，路径相对本次扫描根。`evidence` 标明清单和识别方式，`unresolved` 列出继承、重名或缺失等待确认关系。先核对 warnings、跳过目录、构建约定和版本锁，再将确认过的图交给 multi-repo-delivery 排序。

可识别 npm workspace 与本地路径、Cargo 路径、uv 与 Poetry 路径、Gradle 字面量 project 引用和 Maven 直接坐标。扫描 build.gradle.kts 时按层跳过嵌套块注释，build.gradle 按首个结束符处理。工作区别名、动态表达式、复杂字符串插值、条件依赖、同名外部包、跨仓服务调用仍需源码或构建证据。空数组只表示未发现可解析的本地边。大型项目先扫仓库，再缩小到模块，保留上层公共依赖的证据。

按当前任务的模块读取 `stack_hints` 和可选的 `script_names`。核实是业务代码、测试还是构建辅助工具，检查锁文件、工作区脚本及前后钩子。只给候选工具传已核实的目标栈，不能将全仓语言合并给每个任务。交接中保留模块相对路径、入口、验证点和无法静态判定的调用边。

用模块路径、证据文件、语言与框架、入口、构建和测试候选说明项目。沿一条实际请求或命令追到结果，列明跨模块调用、数据流、相关测试及无法静态确认的边界。脚本列出的入口和框架均为线索，未执行的命令标注未验证。

只读分析到此结束。要求接续开发时用 project-planning 对照交接与当前工作区。需要独立新建同类项目时将参考目录保持只读，把可观察行为交给 project-creation。
