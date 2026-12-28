# CodeWeave

CodeWeave（经纬）是一套面向 Codex 的 AI 软件工程增强技能库，覆盖项目创建、需求分析、架构设计、编码实现、自动化测试、代码审查、故障诊断、项目交付及跨会话持续开发。重点支持 Java、Rust、Python、JavaScript、TypeScript、Vue 和 Kotlin，融合 UI/UX 设计、Rust GUI、数据库、分布式系统与 DevOps 等专业能力，通过模块化管理、多技能协作与自动化验证，提升 AI 的工程实践能力、开发效率和交付质量。

**v6.0.0** · [English](README.en.md) · [34 个技能](INDEX.md) · [安装与回退](docs/setup.md) · [更新记录](CHANGELOG.md) · [发布版本](https://github.com/IFREELIFE/CodeWeave/releases)

v6.0 提供七种项目预设，生成可编辑的源码、启动步骤以及复工检查清单。新增[七栈边界测试](tests/stacks/README.md)、[四套 Rust GUI 验证](tests/gui/README.md)和[服务恢复演练](tests/services/README.md)。查看[实测对照与验证边界](REVIEW-v6.md)。

例如在完整仓库的 PowerShell 中运行 `python skills/project-creation/scripts/scaffold.py fastapi "$HOME/stock-demo"`。请指定库外的新目录。可选 `spring-vue`、`axum`、`fastapi`、`egui`、`tauri-vue`、`android`、`polyglot`。先读生成目录里的 HANDOFF.md，核实依赖和运行环境再启动。

## 快速开始

v5.2 加入[三组编码对照](tests/comparison/README.md)。24 个会话分别提交 8 类任务，三个条件均通过全部短题。当前数据尚不能证明技能带来成功率提升。

在 Windows 安装 Git 2.41+、Python 3.11+、Node.js 22+ 和 Codex。可自选克隆目录。以下命令只接入基础技能，按需另装公开检索和委托审查工具。

```powershell
git clone https://github.com/IFREELIFE/CodeWeave.git
Set-Location CodeWeave
py -3 -m pip install --only-binary=:all: PyYAML==6.0.4
py -3 -B -X utf8 scripts/install.py install
py -3 -B -X utf8 scripts/install.py status
```

已有手工接入时保留原配置，只用 `status` 核对路径。仅体验仓库可运行 `py -3 -B -X utf8 scripts/doctor.py --portable`。完整验证需要[可选环境](vendor/TOOLS.md)。历史评审见 [v5.0](REVIEW-v5.md)、[v4.0](REVIEW-v4.md)、[v3.5](REVIEW-v3.5.md) 和 [v3.0](REVIEW-v3.md)。

## 如何开始一项工作

长期项目可直接说“按上次交接继续改库存，先看分支和公共配置，再验收当前版本。保留我的修改，不要部署”。按[长期项目里程碑](skills/project-acceptance/references/milestone.md)连接创建或接手、计划与任务、交接和综合验收。工具只在本机运行，证据按项目约定留存。普通小修无需建立任务表。

在目标项目中直接描述任务即可。说清需要交付的结果、参考对象、目标技术栈和限制。下面四种请求可以分别使用。

- **接手**　“只读接手这个仓库，找出下单入口、构建命令和库存扣减调用链。把库存字段更名的影响列到消费者和回归用例。”
- **新建**　“参考只读 Java 样例的入库、出库行为，在空目录用 Rust 和 Vue、TS 创建同类项目。先跑通一条业务链，给出差异和启动方法。”
- **续做**　“按交接继续开发低库存提醒。先检查分支和我改过的文件，保留本地改动，补边界测试并更新项目内进度。”
- **验收**　“验收当前版本的下单和退款流程，核对测试报告、实际修订和未验证环境。不要部署。”

| 需要处理的环节 | 对应能力 |
|---|---|
| 项目理解和推进 | 识别、创建、规划、参考对照、跨会话恢复、影响分析 |
| 语言及联调 | Java、Rust、Python、JS 与 TS 共用入口、Vue、Kotlin、跨端契约 |
| 设计和质量 | UI、现代 Web、后端架构、数据库、调试、自动化测试、代码审查、项目综合验收 |
| 交付和运行 | Git、CI/CD、Docker 与 Linux、应用安全、性能、可观测性 |
| 复杂工程 | 分布式一致性、多仓库与多模块协同、旧系统迁移 |
| 其他 | 个人库维护、公开资料检索、按日期学习、有线网络排查 |

## v5.0 常用场景

- **Rust 桌面应用**　“使用 Rust 创建一个 egui 桌面应用。导入一批数据，后台计算并显示结果，允许取消，关闭时回收任务。”从 [Rust GUI 指南](skills/rust-engineering/references/gui.md) 选择框架，可先试用 [eframe 样例](tests/desktop/README.md)。
- **追踪消费者**　对选定 Python、JS 或 TS 源码做[直接调用复核](skills/change-impact-analysis/references/calls.md)。改动前后对比命中，补查模板、动态注册和跨服务调用。
- **排障与恢复**　按[故障复现](tests/FAULTS.md)核实锁等待、重复写入和取消，再参考[三条集成流程](tests/PROJECTS.md)核对刷新、超时和重启后的业务状态。
- **跨会话验收**　按[交接约定](skills/project-planning/references/handoff.md)记录需求与决策编号。严格里程碑从 v4.0.1 起要在测试前用 `--freeze` 固定范围，验收时从独立记录取得 `--policy-sha256`。v5.0.1 起每项结果须记录执行时的 `policy_sha256`，已验任务须记录 `verified_policy_sha256`。历史记录保留原件，可人工复核。严格验收缺少绑定时需重测，详见[里程碑说明](skills/project-acceptance/references/milestone.md)。

## 维护入口

在库根目录执行，使用带 PyYAML 的 Python 3.11+。本机可用 `.\.runtime\reach\Scripts\python.exe` 代替 `py -3`。当前版本见 [VERSION](VERSION)。

```powershell
py -3 -X utf8 scripts\doctor.py
py -3 -X utf8 scripts\doctor.py --review
py -3 -X utf8 scripts\doctor.py --discovery
py -3 -X utf8 scripts\evaluate.py --json
py -3 -X utf8 scripts\run-tests.py
```

- 普通检查覆盖清单、索引、入口、资源、全局联接、离线搜索、委托审查和检索权限。旧入口 check-tools.py 也会执行统一检查。
- review 另列维护清单，并显示当前工作区 Git 与 OCR 的审查范围。discovery 在临时目录启动本机 Codex 检查跨项目发现，不提交模型任务。
- 回归测试使用临时样例和模拟分页数据。按日期学习、以太网排查另需实际场景验收。测试不会登录账号或发起真实网站查询。
- 多语言构建和浏览器实测单独执行。先核对[新增依赖](vendor/TOOLS.md)，按[复跑说明](REVIEW-v3.5.md#复跑工程验收)准备库外副本，再用 [accept-labs.py](scripts/accept-labs.py) 核对六项工程结果。MySQL 属于可选的独立环境演练。
- [技能清单](config/manifest.yaml) 维护来源、版本、资源和依赖，名称与描述以各 SKILL.md 为准。新增或归档时同步维护清单和索引。

在任意本机项目打开新对话，Codex 会根据全局指令优先检索[个人技能索引](INDEX.md)。需要明确指定时，可输入 `$manage-personal-skills 检查技能库和索引是否一致`。

## 审查范围与完成度

使用 `scripts/review_coverage.py` 只读对照本库 Git 与 OCR 清单。默认针对工作区，包含未忽略的新文件。以下命令分别检查工作区、单次提交和分支差异。

```powershell
py -3 -X utf8 scripts\review_coverage.py
py -3 -X utf8 scripts\review_coverage.py --commit 7a48180 --json
py -3 -X utf8 scripts\review_coverage.py --from HEAD~1 --to HEAD
```

按 OCR 的路径与状态逐条统计，补入 Git 独有路径。重命名表示不一致时核对 git_only 和 ocr_only。报告列出工具选中、排除原因和补读路径。普通文件用 `--reviewed` 确认相对路径，重复确认只计一次。未传入时为零，空范围不计算百分比。没有自动登记或历史追踪。资源哈希一致仅表示字节一致。

同一路径先暂存删除再新建时，报告保留两条变更。先看 `--json` 的 files，每条包含 path、status 和 reviewed。核对新文件后可用 `--reviewed-status added sample.py`。同次也核对了旧文件的删除时，另加 `--reviewed-status deleted sample.py`。仅传有歧义的文件名会报错。

## 技能选择与协作

索引列出入口和选择原则。按需查看[协作流程](config/workflows.yaml)中的操作顺序和协作条件。先按用户点名、任务目标和限制判断，再读对应入口。评估公开仓库时只查资料，要求接入时再检查库内重复项和工具权限。开发前端功能时先查指南，完成实现和验证后再审查差异。

在库根目录可用脱敏短语预览规则。命令只显示候选，不能识别所有否定语义，也不会安装工具、联网或执行技能。命令行可能被终端保存到历史记录，请勿输入原始对话或项目资料。

“设计后台服务”和“为订单设计 REST API”指向后端架构。“后台管理界面”和“评审前端的界面设计”优先使用 UI 设计。涉及代码差异或实际开发时才补充相应的审查和实现流程。

“设计后台服务和管理界面”会列出 UI 和后端两项候选。“只在本地”“不要联网”等限制优先于公开检索技能的点名。候选脚本只提供建议，实际执行仍需核对完整请求中的权限和范围。

由 Codex 先读原始请求，区分产品背景、交付对象与依赖，再用脱敏短语交叉检查。保留多行任务的换行。私有或离线任务使用 `scripts/route.py --offline`，省略敏感数据。这个参数只控制候选，执行时同样遵守用户的联网限制。

```powershell
py -3 -X utf8 scripts\route.py '实现一个支持键盘操作的弹窗'
py -3 -X utf8 scripts\route.py '检查以太网协商速率'
py -3 -X utf8 scripts\route.py --offline --stack vue --stack ts --json '按上次交接记录继续开发库存功能'
py -3 -X utf8 scripts\usage.py --show
```

`--stack` 仅填已核实的目标技术栈，可重复传入。实现任务已明确语言时以任务为准。`--json` 只返回技能名和相对入口。`evaluate.py` 核验固定场景的命中、排除、点名和组合顺序。新增技能时同步[单项场景](tests/scenarios.yaml)与[组合场景](tests/combinations.yaml)，再用独立输入验证实际行为。

**使用统计默认关闭。** 要启用时，将 [权限配置](config/policies.yaml) 中的 `maintenance.statistics` 改为 `true`，重新生成索引并体检。关闭时改回 `false` 并刷新索引。开启后按照索引提示，在任务结束时按每个实际使用的技能计一次。没有后台监控，跨项目不可写、用户要求只读或不留存时跳过，因此统计可能不完整。

计数命令示例为 `py -3 -X utf8 scripts\usage.py --record modern-web-guidance success`。结果仅允许 success、dependency、permission、network、incomplete、other，分别表示成功、缺依赖、权限不足、网络错误、结果不完整和其他失败。只在本机 `.runtime/usage.sqlite3` 保存技能名、结果类别和累计次数。关闭后不再读写，原有计数保留。数据库不纳入 Git。

## 接手、创建和持续开发

按当前任务选用以下入口。项目技术栈按模块分别核对，按需补充具体语言、架构、UI、数据库、测试和审查。

| 可以这样提问 | 交付与边界 |
|---|---|
| [$project-intelligence](skills/project-intelligence/SKILL.md) 只读接手这个仓库，梳理模块和下单调用链 | 按模块列出技术栈、入口、测试和证据。静态识别不执行项目脚本，调用链需要再核对源码 |
| [$project-creation](skills/project-creation/SKILL.md) 参考这个本地样例，用 Python 在另一个目录实现同类工具，补测试和运行说明 | 只读参考，检查目标，独立实现并对照业务行为。也可从空目录开始，无需参考工程 |
| [$project-planning](skills/project-planning/SKILL.md) 为库存系统制定分阶段实施计划，先不改代码 | 列出依赖、责任分工、可观察结果、失败条件和验证方法。只要方案时不写文件 |
| [$reference-project-development](skills/reference-project-development/SKILL.md) 对照两个项目的业务行为 | 分出一致、差异和未知项。对照脚本只报告场景编号 |
| [$project-continuity](skills/project-continuity/SKILL.md) 按上次交接继续开发，保留当前改动 | 核对实际文件与进度，按最新要求实现、回归并更新交接 |
| [$change-impact-analysis](skills/change-impact-analysis/SKILL.md) 改字段前检查受影响范围 | 找直接与间接消费者、兼容期、验证命令和回退条件 |
| [$project-acceptance](skills/project-acceptance/SKILL.md) 验收当前版本并列出交付阻断项 | 核实修订、必验环境、测试进程和报告。缺失或跳过的项目单列，验收本身不触发发布 |

识别覆盖 Java、Kotlin、Rust、Python、Vue、JavaScript 和 TypeScript。已有工程沿用原栈，新项目以用户要求为先。只读脚本需要 Python 3.11+。在库根可用以下命令单独检查，参数使用真实目录路径。

```powershell
py -3 -I -B -X utf8 skills\project-intelligence\scripts\inspect_project.py $project
py -3 -I -B -X utf8 skills\project-creation\scripts\check_target.py $target --reference $project
```

识别结果提供静态线索。默认跳过隐藏项、依赖目录、常见产物与链接，扫描上限为 3 万个目录项、32 层、单文件 256 KiB、总内容约 8 MiB。检查警告并按需缩小范围。目标检查拒绝非空目录、路径联接和参考目录重叠，写入时仍需防止并发覆盖。

需要持续开发且允许留存时，优先更新项目已有记录，否则可在项目内使用 [HANDOFF.md 的建议格式](skills/project-planning/references/handoff.md)。下次在对应项目发起续做。没有后台任务，项目进度不进入个人技能库。未运行的构建或测试会单独标明。

## 调试、测试与数据库

可以直接描述任务，也可以点名技能。以下三个入口用本地参考文档，不安装上游插件，不自动连接服务。路由脚本只预览候选，执行范围以完整请求为准。

| 可以这样提问 | 主要结果 |
|---|---|
| [$systematic-debugging](skills/systematic-debugging/SKILL.md) 订单偶尔重复写入，先查原因，只读 | 给出复现条件、正常对照、根因证据及待验证项。幂等边界由后端架构协助核对 |
| [$automated-testing](skills/automated-testing/SKILL.md) 只补重试的回归测试，不改业务代码 | 验证返回值和实际写入次数，报告失败、跳过和未运行项。测试暴露缺陷时保留失败证据 |
| [$database-engineering](skills/database-engineering/SKILL.md) 根据这份执行计划分析慢查询，评估索引和回滚 | 离线分析行数、过滤、排序和索引读写代价，给出验证方法。缺实测时不承诺加速 |

组合请求可以说“查明重复写入的原因，补回归测试，再检查租户唯一约束”。需要实际修复时说明允许的修改范围。只审查现有 Git 差异时继续由代码审查技能主导。资料来源和筛选方式见[工具记录](vendor/TOOLS.md)。

## UI 设计与后端架构

- [UI/UX Pro Max](skills/ui-ux-pro-max/SKILL.md) 适合“给中文订单后台设计统一的深色主题”。先核对产品类别，再分别选择风格、颜色、字体和图表。保留已有品牌规范，后台按操作流程组织，不直接套用落地页模板。网页实现再用现代 Web 指南，重要改动交付前审查。
- [后端架构与接口](skills/backend-architecture/SKILL.md) 适合“为订单和库存设计后端架构，处理断网重试与并发扣减”。系统和接口两个模块按需读取，形成一个入口。设计任务交付架构、取舍、契约和验收方法，无需连接数据库或部署。相关接口状态供 UI 设计使用。

直接用自然语言或点名 `$ui-ux-pro-max`、`$backend-architecture`。新建完整网站时按任务需要组合使用。下列命令在库根运行，仅向终端输出。

没有明确行业的管理后台使用通用 SaaS 检索词。先确认产品与具体页面，再按页面分别生成。用 `--page-type` 选择 login、register、reset、dashboard、list、detail、form、settings 或 landing。列表保留筛选和表格，登录页提供认证与找回入口，仪表盘按指标与趋势组织。多页面请求拆开处理。

用 `--theme` 指定本次输出，用 `--allow-theme` 增加可切换主题，用 `--exclude-theme` 排除禁用主题。支持切换不改变默认主题。JSON 的 page_type、pattern.sections 和 theme_policy 分别记录页面、操作顺序和主题约束。默认与禁用冲突时停止生成。单次渲染一个主题，交付前按原意复核实际背景、操作流程与行业。

```powershell
$python = '.\.runtime\reach\Scripts\python.exe'
$ui = 'skills\ui-ux-pro-max\scripts\design.py'
& $python -I -B -X utf8 $ui '分析仪表盘 深色模式' --design-system --lang zh-Hans --json
& $python -I -B -X utf8 $ui '订单管理后台' --design-system --page-type login --theme light --allow-theme dark --lang zh-Hans --json
& $python -I -B -X utf8 $ui '个人主页' --design-system --theme dark --style minimalism-and-swiss-style --format markdown
& $python -I -B -X utf8 $ui 'minimalism swiss' --domain style --json
& $python -I -B -X utf8 $ui --contrast '#60A5FA' '#111827'
& $python -I -B -X utf8 scripts/route.py '设计订单和库存的后端架构'
```

入口保留上游的只读查询、设计系统、CSS 与 DTCG 输出。单次生成一个主题，遇到双主题需求时分别指定 --theme light 和 --theme dark。自然语言支持常见的主题切换、否定及风格词，其他风格可从 --domain style 返回的 Style ID 中选择并通过 --style 指定。持久化、强制覆盖及 HTML 预览开关关闭。需要保存时先核验结果，再按项目约定写入指定位置。字体索引和示例 URL 仅供参考，本地检索不下载字体。

## 前端开发

可直接描述网页任务，也可以输入 `$modern-web-guidance 帮我检查这个弹窗的键盘操作和焦点恢复`。需要扫描整个项目时可说“检查旧的前端写法，只报告，不改代码”。[技能入口](skills/modern-web-guidance/SKILL.md) 使用本地 Node.js 22+ 与 [固定版本的离线资源](vendor/modern-web-guidance/UPSTREAM.md)。迁移技能库时请一起保留 `vendor/`。

## 代码审查和公开资料

维护时用 `scripts/check-updates.py --online` 只读比较两个 GitHub 发布页、npm 版本和两个仓库的默认分支提交。分支变动不代表本地使用的文件有变化。无参数时离线列出固定版本。常规体检不联网。需要真实检索验收时使用 `scripts/run-tests.py --online`，仅请求五个固定公开样例，不使用账号或付费服务。

[权限配置](config/policies.yaml) 限制公开检索渠道和分页上限。其余安全约束由体检核对，不能替代操作系统权限。依赖记录、恢复、上游核对与回滚步骤见 [工具维护](vendor/TOOLS.md)。

- [委托审查](skills/open-code-review-delegate/SKILL.md) 可用 `$open-code-review-delegate 审查当前工作区，只报告不改代码`。本机 OCR 解析 Git 差异范围及规则，当前 Codex 负责审查。无需另配 OCR 模型密钥，仍消耗当前模型额度。交付前检查由技能指令触发，没有添加 Git 钩子。
- [公开资料](skills/agent-reach/SKILL.md) 可用 `$agent-reach 读取 V2EX 的 Python 节点最新三个帖子`。个人入口仅开放 GitHub、V2EX、B 站、YouTube 和网页五类只读操作。仅提交公开内容，网页检索会使用 Exa 或 Jina。联网受限时需要按当前环境授权。
- 在本目录运行 `py -3 -X utf8 scripts\check-tools.py` 可离线检查技能索引、新工具的版本和基本功能。需要 Python 3.11+ 和 PyYAML。若 Windows 启动器找不到 Python，请直接使用已安装的 Python 可执行文件。
- 两项工具的运行文件位于 `.runtime/`。公开检索的临时状态保存在系统临时目录，二者均不进入 Git。上游说明及许可保留在 `vendor/`。更换电脑或回滚版本时，按[安装记录](vendor/TOOLS.md)恢复匹配的程序。

## 技能如何积累

1. 先按用途查重。有合适的技能就复用，个人流程有变化时更新原技能。
2. 有新的可复用流程时，参考[模板](templates/skill.md)写入 `skills/<英文短名>/SKILL.md`，保存后在任务中验证。只保留通用方法和个人偏好。
3. 验证过的修复优先写回原技能和回归测试。较长的经验按[经验模板](templates/experience.md)记录适用条件、处理方法和复测标准。可参考[维护经验](skills/manage-personal-skills/references/lessons.md)。
4. 在本目录运行下列命令生成并复核索引，依赖 Python 3 和 PyYAML。将实际变化记入[更新记录](CHANGELOG.md)，检查后用本地 Git 保存版本。

```powershell
py -3 -X utf8 scripts\index.py
py -3 -X utf8 scripts\index.py --check
git status --short
```

停用的技能放入 `archive/`，避免继续参与匹配。不要将原始对话、密钥、客户文件或私有项目内容写入本库。

## 本机接入

首次在新电脑上使用时，先克隆仓库并准备带 PyYAML 的 Python 3.11+。在仓库根目录运行 `py -3 -X utf8 scripts\restore.py` 可预览缺失组件的恢复计划。Git 不包含 `.runtime/`、本机目录联接或 Codex 用户配置。请按[工具与依赖说明](vendor/TOOLS.md)核对所需环境。以下路径以原 Windows 环境为例。

- 文件保存在 `D:\MySkills\skills`。Windows 目录联接 `%USERPROFILE%\.agents\skills` 指向这里。两处看到的是同一批文件，删除一处的技能也会影响另一处。
- 跨项目使用规则在 `%USERPROFILE%\.codex\AGENTS.md`。用户配置在 `%USERPROFILE%\.codex\config.toml`。这两个文件不在本库的 Git 历史里。
- 如果找不到技能，检查目录联接、索引和入口文件。可在库外目录用 PowerShell 运行下列命令，检查新会话是否加载个人技能和全局规则。浏览器云端或其他电脑需要单独接入本库。

```powershell
Get-Item "$HOME\.agents\skills" | Select-Object LinkType, Target
$context = codex debug prompt-input | Out-String
$context.Contains('manage-personal-skills:')
$context.Contains('每项任务先查个人技能库')
```

## 许可

CodeWeave 的原创内容采用 [MIT 许可证](LICENSE)。[vendor/](vendor/) 下的第三方内容保留各自的许可证和版权声明。
