---
name: project-creation
description: 从空目录或只读参考样例创建独立可运行的项目、服务、应用或命令行工具。含 Spring Boot + Vue、Axum、FastAPI、egui、Tauri + Vue、Android Compose 和多语言项目生成、验证与交接。仅分析、规划或改原工程时无需新建项目。
---

# 创建可运行项目

同一输入分别验证复用入口和用户入口。注入中途失败，核查输出、诊断、退出状态和残留文件。

确认用户要交付的功能、目标目录、运行平台、技术栈与限制。只要计划时用 project-planning，只读时不创建文件。用户要求实现时直接推进至完整交付，先验证第一条可运行流程，再继续剩余需求。

## 保护输入和目标

库内有匹配预设时，先核对平台与业务模型，调用 [生成器](scripts/scaffold.py) 的 `python scaffold.py <预设> <新目录> [--reference <只读参考>]`。预设依次为 `spring-vue`、`axum`、`fastapi`、`egui`、`tauri-vue`、`android`、`polyglot`。脚本按白名单从完整 CodeWeave 仓库取材，拒绝在库内生成。使用独立目录，失败时保留现场。无匹配时沿用下方流程。

阅读生成的 HANDOFF.md，再按需求调整模型、名称、依赖和测试。生成器不会安装依赖或启动服务。明确开发库和目标平台后验证启动、失败重试与退出，按实际结果更新交接记录和 impact.json，用 project-continuity 保存复工快照。

1. 明确参考来源与新项目目录。已有本地样例按需用 project-intelligence 只读检查，从需求、测试和可见行为整理正常输入、结果、失败路径、保留项与期望变化。标明未知项。核对许可及素材使用范围，独立实现。不要修改参考仓库、复用私有配置或运行来历不明的脚本。
2. 写入前用[目标检查脚本](scripts/check_target.py)确认路径。把 `$target` 设为独立工程目录，有本地参考时用 `--reference` 逐个传入工程根目录，没有就省略该参数。独立副本用实际库根。通过目录联接时从真实库根的 `skills/project-creation/` 解析相对链接。

```powershell
$lib = Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target
py -3 -I -B -X utf8 (Join-Path $lib 'skills\project-creation\scripts\check_target.py') $target --reference $reference
```

3. 只在检查通过的空目录或新目录中初始化。脚本只检查当时的状态。创建时再次确认路径和空闲状态，以独占方式新建文件，遇到冲突保留原内容。目标非空时先判断是否属于续做。若用户指定独立项目，在授权范围内使用合适的新子目录或同级目录，避免与参考目录重叠。不要清理现有目录、强制覆盖、写入联接目标或把业务文件放到个人技能库。缺少 Python 时用原生文件工具等效核对真实路径和每层链接。

## 实现并验证

项目需要长期维护时，在第一个可运行版本明确目标仓库、模块边界和必验行为。与 project-planning 约定任务、证据有效期及前置依赖。按 project-acceptance 的里程碑流程保留项目内证据。未经授权不初始化 Git，缺少历史时保留人工核查。

参考[项目类型和首项交付](../../vendor/project-scaffolding/working-slice.md)。显式技术要求优先。未指定时优先考虑 Java、Kotlin、Rust、Python、Vue、JavaScript、TypeScript，按交付对象选择需要的组合。已有平台或框架约定优先沿用。先明确最小可验证的业务操作和错误场景，复杂项目用 project-planning 拆分。

- 从入口、核心逻辑、必要的持久化或接口、测试和运行说明开始。按需配合 backend-architecture、database-engineering、ui-ux-pro-max 和 modern-web-guidance。用真实交互或命令走通数据和错误路径，避免以空目录、欢迎页、固定返回值替代所需功能。
- 核对依赖、构建脚本和安装钩子。只在许可范围内运行，离线时优先使用本机工具和现有依赖。保留可复现的版本配置，不擅自安装全局工具、初始化 Git、推送、发布、连生产服务或执行真实迁移。
- 结合 automated-testing 分别确认生成、编译或语法检查、启动、业务验收。Java/Kotlin 核对构建和测试任务，区分 JVM 与 Android 运行。Rust 核对 Cargo 工作空间与实际命令。Python 核对模块或 CLI 入口。Vue、JS、TS 核对前端构建、类型检查和可见操作。遇到失败先定位原因，修复后重跑。若有参考样例，用相同输入对照预期输出，确认原文件未变。

命令行工具需核对标准输出、退出码与错误输出。跨语言实现时检查数字精度、空值、排序和文本编码。按要求区分业务结果一致与逐字节一致，明确尚未验证的输入范围。

交付项目路径、运行和测试命令、每项结果及未验证原因。重大 Git 变更按 open-code-review-delegate 复核。需要持续开发时按 project-planning 的[基础交接](../project-planning/references/handoff.md)留下下一步。只要求一次性样例时不用额外写交接文件。
