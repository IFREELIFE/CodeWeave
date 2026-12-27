# 个人技能索引

由 `scripts/index.py` 根据技能定义生成。

- [agent-reach](skills/agent-reach/SKILL.md) — 用 Agent Reach 补充公开资料检索。适用于 GitHub 仓库与 Issue、V2EX 讨论、B 站公开视频信息、YouTube 字幕或普通搜索无法完整读取的公开网页。只读，不用于私人链接、登录、发帖或付费转录。
- [architecture-evolution](skills/architecture-evolution/SKILL.md) — 规划和实施渐进替换、遗留系统现代化、大规模重构与技术债治理。包含行为基线、兼容迁移、架构决策和退役条件。单一表迁移由数据库工程处理。
- [automated-testing](skills/automated-testing/SKILL.md) — 编写或改进单元测试、集成测试、端到端测试、Playwright 用例，制定测试策略，补回归、分析覆盖缺口与不稳定用例。单纯运行已有测试、人工试用产品和测速无需触发。默认沿用项目工具。
- [backend-architecture](skills/backend-architecture/SKILL.md) — 设计或评审后台服务、系统架构、后端模块、存储选型、事务与幂等、REST API 契约、OpenAPI、系统扩容和架构决策。适合新系统或重要改造。单纯调用现有接口、后台界面样式修改、普通代码审查无需触发。
- [change-impact-analysis](skills/change-impact-analysis/SKILL.md) — 改字段、接口、事件、配置或模块前后追踪消费者，检查兼容性和回归范围。适用于跨层影响评估与遗漏复核，纯 Git 差异审查用代码审查技能。
- [container-linux](skills/container-linux/SKILL.md) — 编写 Dockerfile、Compose、Nginx 和 systemd 部署配置，核对环境隔离、启动依赖、持久化与回滚。纯应用特性开发无需部署。
- [contract-integration](skills/contract-integration/SKILL.md) — 对齐服务端、Web、移动端及消息消费者的数据契约。核对 DTO、序列化、版本兼容、生成客户端与跨语言联调。仅设计新 API 时先用后端架构。
- [database-engineering](skills/database-engineering/SKILL.md) — 设计关系数据库表结构与约束，编写和改进 SQL，离线分析慢查询与已有执行计划，评估索引、数据迁移、校验与回滚。存储选型、服务边界和 API 契约由后端架构技能主导。默认不连库。
- [delivery-pipeline](skills/delivery-pipeline/SKILL.md) — 设计、修复 CI/CD 和 GitHub Actions 流水线，验证工件、环境隔离、分批上线与回滚条件。生成配置不触发外部发布。
- [distributed-systems](skills/distributed-systems/SKILL.md) — 设计和验证跨服务一致性、消息去重、缓存失效、高并发限流、补偿和故障恢复。单库事务、存储选型或普通服务拆分先用后端架构。
- [git-delivery](skills/git-delivery/SKILL.md) — 整理工作树、分拆提交、处理分支冲突、制定 Git 回退与版本发布步骤。单纯审查差异交给委托审查，默认不推送。
- [java-engineering](skills/java-engineering/SKILL.md) — 实现和维护 Java、Spring Boot 服务，处理事务边界、JVM 并发与 Maven 或 Gradle 构建。服务选型和抽象架构由后端架构负责。
- [javascript-typescript](skills/javascript-typescript/SKILL.md) — 编写和重构 JavaScript、TypeScript、Node.js 模块，处理类型收窄、运行时验证、模块解析、异步取消和包导出。浏览器界面或 Vue 组件按需配合对应技能。
- [kotlin-engineering](skills/kotlin-engineering/SKILL.md) — 开发 Kotlin JVM、Android 和 Compose 应用，处理 Gradle、协程取消、Flow、生命周期、互操作和离线状态。仅出现 Gradle Kotlin DSL 不能判定使用本技能。
- [manage-personal-skills](skills/manage-personal-skills/SKILL.md) — 在 D:\MySkills 创建、改进、查重、归档个人 Codex 技能，或检查技能索引和跨项目发现。适用于审查和维护个人技能库（skill 库、skills 库）、沉淀可复用流程。
- [modern-web-guidance](skills/modern-web-guidance/SKILL.md) — 开发或审查 HTML、CSS、浏览器端 JavaScript 和框架中的前端交互时，离线检索现代 Web 实践。适用于响应式布局、弹窗、表单、动画、无障碍、性能、浏览器兼容与旧网页改造。纯后端、构建配置、文案修改和普通问答无需触发。
- [multi-repo-delivery](skills/multi-repo-delivery/SKILL.md) — 协调多个仓库、工作区或包的依赖变更、受影响构建和版本发布顺序。输入是已核实依赖图，单仓库技术栈扫描用项目识别。
- [open-code-review-delegate](skills/open-code-review-delegate/SKILL.md) — 在 Git 项目审查代码、工作区、提交、分支差异或 PR。完整功能、大范围修改、重构以及权限、支付、数据处理逻辑改动完成后，在交付前主动使用。委托 Codex 审查，无需独立模型密钥。纯视觉评审由 UI 技能主导，仅改文案、颜色或格式可跳过，除非用户明确要求代码审查。
- [performance-engineering](skills/performance-engineering/SKILL.md) — 建立性能基线，定位 CPU、内存、I/O、排队与吞吐瓶颈，进行受控基准、负载测试和优化前后对照。单条 SQL 调优优先数据库工程。
- [project-continuity](skills/project-continuity/SKILL.md) — 根据项目交接、实际分支和文件内容恢复进度。用于中断后接手、跨会话续做、检查过期记录和用户改动。初次拆解任务由项目规划负责。
- [project-creation](skills/project-creation/SKILL.md) — 从空目录或只读参考样例创建独立可运行的项目、服务、应用或命令行工具。完成源码、依赖配置、启动、业务验证和交接，支持跨技术栈实现同类功能。仅要求分析、规划或在原工程内改功能时无需新建项目。
- [project-intelligence](skills/project-intelligence/SKILL.md) — 接手已有项目，识别技术栈、工作区、模块结构、入口、构建与测试方式，梳理真实调用关系。适用于多语言仓库和只读项目分析。简单改动、技术选型问答和从空目录创建工程无需全库扫描。
- [project-planning](skills/project-planning/SKILL.md) — 制定软件项目开发计划，按功能拆解任务、依赖和分阶段验收，记录基础交接或恢复上次项目进度后继续开发。适合长期或跨模块项目。单文件小修、通用问答、课程进度和单项测试策略无需触发。
- [python-engineering](skills/python-engineering/SKILL.md) — 实现 Python 包、CLI、异步服务和 FastAPI 接口，处理类型约束、隔离环境、事件循环与性能。单纯运行已有命令不触发。
- [reference-project-development](skills/reference-project-development/SKILL.md) — 从参考源码、文档、截图或演示提取行为，对比功能差异，独立跨栈实现同类产品并核对结果。只读对比不生成工程，原地修复沿用现有项目。
- [rust-engineering](skills/rust-engineering/SKILL.md) — 实现 Rust 库、CLI 和异步服务，解决借用与生命周期、Tokio 取消安全、工作区 feature 和性能问题。
- [secure-development](skills/secure-development/SKILL.md) — 防御性设计身份认证、访问控制、租户隔离、敏感数据处理、依赖和配置权限。用于应用安全加固与负向回归。
- [service-observability](skills/service-observability/SKILL.md) — 设计和排查结构化日志、指标、分布式追踪、告警及 SLO，核对日志隐私和告警可执行性。普通图表设计交给 UI 技能。
- [study-by-date](skills/study-by-date/SKILL.md) — 已有按日期安排的学习计划，用户报出日期想上当天的课，约定按日期上课或结合新试题调整进度时使用。普通日期问答、考试时间通知、日程提醒不触发。
- [systematic-debugging](skills/systematic-debugging/SKILL.md) — 排查程序报错、测试失败、偶发故障、并发重复写入、版本回归和异常行为。用最小复现和对照实验定位根因，并在获准修复时验证。只审查代码差异、只补测试或诊断有线连接时使用对应技能。
- [ui-ux-pro-max](skills/ui-ux-pro-max/SKILL.md) — 离线设计或评估 Web、移动和桌面界面的视觉系统。用于后台管理界面、仪表盘、电商、个人主页、页面改版、UI/UX 评审、配色、字体、图表、信息密度、主题及设计令牌。后台服务、系统架构、纯文案、单纯浏览器 API 或非界面图片创作无需触发。
- [vue-engineering](skills/vue-engineering/SKILL.md) — 实现 Vue 单文件组件、组合式逻辑、Pinia 状态、Vue Router 路由及 Vite 构建。视觉方案使用 UI 设计，纯浏览器规范交给 Web 指南。
- [windows-ethernet-check](skills/windows-ethernet-check/SKILL.md) — 在 Windows 上只读排查以太网未识别、协商速率异常、网口间歇断连。适用于热点与有线并用时单独验通有线，或比较直连、墙口和维修后复测。纯 Wi-Fi 信号问题无需触发。

## 选择与协作

先由 Codex 读完整请求，确认权限、交付对象与排除项，逐项选择主技能，再读入口。只在需要时加入协作技能，同一环节只执行一次。候选脚本仅用于交叉检查。离线或私有任务禁止公开检索，含点名技能，检查时使用 --offline。按原始需求验收实际结果。

- 个人库维护 → manage-personal-skills。查重、最小修改、刷新索引、体检与回归，仅保存本次库改动。 配合 open-code-review-delegate（改动脚本时审查差异，并补读 Markdown）。
- 代码审查 → open-code-review-delegate。确认本地 Git 范围，核对测试并报告覆盖。仅审查时不改代码。 配合 modern-web-guidance（涉及浏览器交互时核对对应指南）。 配合 backend-architecture（涉及服务边界、数据一致性或接口契约变更时复核设计）。 配合 automated-testing（发现缺少回归断言时说明用例，获准补测试后再写入）。
- 项目创建与参考开发 → project-creation。尊重指定技术栈，隔离参考目录并核对新目标。实现完整需求，分别验证构建、启动和业务行为。 配合 project-intelligence（有本地参考工程时先只读梳理）。 配合 reference-project-development（需要从参考实现提取行为和对照差异时使用）。 配合 project-planning（复杂需求分阶段验收，需要持续开发时交接进度）。 配合 automated-testing（新工程验证成功、失败和回归路径）。
- 项目识别与接手 → project-intelligence。从清单和源码核对模块、入口、版本及测试线索，标注未知与扫描缺口。只读识别不运行项目。 配合 project-planning（接续长期项目时先核对任务和当前工作区）。 配合 backend-architecture（进一步设计服务边界和接口时协同）。
- 项目规划与基础交接 → project-planning。按可验证的功能拆分依赖，继续开发先核对交接和实际代码。只要计划时仅回复方案。 配合 project-intelligence（现有项目依赖与入口不明确时只读检查）。 配合 project-creation（明确要求落地新工程时执行）。
- 系统化调试 → systematic-debugging。用最小输入和正常对照定位首次偏差，逐项验证假设。只读时给证据和下一步。 配合 automated-testing（把已复现的条件固定为回归测试）。 配合 backend-architecture（涉及幂等、重试或跨服务一致性时核对边界）。 配合 database-engineering（涉及并发约束和查询计划时核对数据层）。
- 自动化测试 → automated-testing。按风险选择测试层级，核对隔离条件，报告实际运行、失败、跳过和重试。只补测试时保留业务代码。 配合 systematic-debugging（测试失败需要定位原因时复现）。 配合 modern-web-guidance（浏览器交互和无障碍行为需要确认时核对）。
- 数据库工程 → database-engineering。按方言和已有计划核对语义、索引代价、迁移与回滚。默认离线，不连库或执行 SQL。 配合 backend-architecture（存储选择、数据归属或事务边界发生变化时复核）。 配合 automated-testing（需要验证查询语义或迁移兼容性时准备隔离用例）。
- UI 视觉设计 → ui-ux-pro-max。确认用户要操作的具体页面，区分默认、可切换和禁用主题，明确传入页面类型和主题，再核对实际布局与配色。 配合 modern-web-guidance（落地网页交互、响应式和无障碍时核对）。 配合 backend-architecture（全栈任务需要设计数据和接口时协同）。
- 后端架构与 API → backend-architecture。根据交付对象判断架构与接口任务。提到管理后台不代表要画页面，调用已有接口也可能同时需要新架构。只要求设计时不执行变更。 配合 database-engineering（需要具体表结构、约束、索引、SQL 或迁移方案时协同）。 配合 automated-testing（需要验证接口契约和幂等行为时补充测试）。 配合 open-code-review-delegate（有本地实现差异且需要审查时按范围复核）。
- 前端开发 → modern-web-guidance。查本地指南，按项目规范实现，验证交互和兼容性。 配合 ui-ux-pro-max（需要新视觉方案或调整设计系统时先确定视觉规范）。 配合 automated-testing（需要浏览器回归用例时选择关键用户路径）。 配合 open-code-review-delegate（完整功能、重构或高风险改动交付前复核）。
- 公开仓库与讨论 → agent-reach。用户限制联网或涉及私有资料时跳过公开检索，即使点名也遵守限制。其余情况按需使用，核对来源和分页。 配合 manage-personal-skills（明确要求接入个人库时先查重和评估权限）。 配合 open-code-review-delegate（需要审查且有本地差异时使用）。
- 按计划上课 → study-by-date。根据已有计划和指定日期选课，独立练习后按原题号反馈。
- 有线排查 → windows-ethernet-check。保留现有联网方式，区分物理网卡，在同一路径上复测。
- 参考项目分析与开发 → reference-project-development。从可观察行为提取验收场景，分清来源和目标，区分刻意变化和偏差。 配合 project-intelligence（阅读本地参考工程）。 配合 project-creation（在独立目录落地）。 配合 automated-testing（把对照样例固定为回归）。
- 跨会话恢复开发 → project-continuity。复核工作区、分支和关键文件，保护已有改动，从可重现的结果续做。 配合 project-planning（对照后续任务与验收条件）。 配合 project-intelligence（只读确认模块和实际入口）。
- 变更影响分析 → change-impact-analysis。按契约追踪生产者与消费者，修改后用真实差异查漏并验证兼容性。 配合 project-intelligence（核实真实入口和调用链）。 配合 database-engineering（判断迁移和回退）。 配合 automated-testing（新增能捕获遗漏的回归用例）。
- Java 工程开发 → java-engineering。对齐 Java 工具链和模块，验证事务代理、并发写入和实际服务行为。 配合 backend-architecture（审视服务边界与契约）。 配合 database-engineering（核对数据库约束、锁和执行计划）。 配合 automated-testing（验证真实事务和错误回滚）。
- Rust 与 Cargo 开发 → rust-engineering。核实 Cargo 成员、特性和所有权边界，验证失败、取消与资源释放。 配合 systematic-debugging（复现挂起、吞吐或内存回归）。 配合 automated-testing（覆盖错误分支和并发交错）。
- Python 应用与服务 → python-engineering。确认解释器及依赖边界，隔离业务逻辑，复验异步异常与接口契约。 配合 automated-testing（测试参数化边界、依赖替身和真实入口）。 配合 backend-architecture（核查接口模型和并发一致性）。
- JavaScript 与 TypeScript 工程 → javascript-typescript。核对执行宿主和模块解析，校验外部输入，分别检查类型与运行时行为。 配合 modern-web-guidance（涉及浏览器兼容与交互时）。 配合 automated-testing（覆盖取消、乱序和构建产物）。
- Vue 应用开发 → vue-engineering。沿用现有 Vue 版本，梳理组件与状态所有权，验证路由、交互和构建。 配合 javascript-typescript（处理类型、异步和模块边界）。 配合 modern-web-guidance（核对原生语义、键盘与浏览器行为）。 配合 ui-ux-pro-max（设计视觉层级与交互反馈）。
- Kotlin 与协程开发 → kotlin-engineering。区分 JVM 和 Android 目标，按协程归属验证取消、状态恢复与构建。 配合 java-engineering（仅在 JVM 互操作、共享服务或工具链相关时）。 配合 automated-testing（对照单元、设备与恢复测试）。
- 跨语言契约与联调 → contract-integration。对照真实请求、响应和错误契约，在旧新版本组合中复验消费行为。 配合 change-impact-analysis（追踪上下游和迁移顺序）。 配合 backend-architecture（处理契约设计分歧）。 配合 automated-testing（把真实边界样本转成回归）。
- Git 变更与版本管理 → git-delivery。核对工作区和提交边界，保护原有暂存内容，验证变更和回退路径。 配合 open-code-review-delegate（提交前按实际差异审查）。 配合 project-continuity（遇到历史记录与工作区冲突）。
- 持续集成与发布 → delivery-pipeline。拆分构建、测试和发布权限，追踪同一工件并验证失败停止与回退。 配合 git-delivery（核对来源提交和发布范围）。 配合 automated-testing（设计失败可见的验证任务）。
- 容器与 Linux 部署 → container-linux。核对镜像、服务依赖、权限和卷，分开验证配置、启动、健康和恢复。 配合 delivery-pipeline（构建和晋级镜像）。 配合 secure-development（检查凭据与运行权限）。
- 应用安全与权限设计 → secure-development。按主体、对象、动作核实授权，验证拒绝时无副作用并保护敏感数据。 配合 automated-testing（隔离环境覆盖允许与拒绝）。 配合 open-code-review-delegate（复核权限变更的代码差异）。
- 性能测量与优化 → performance-engineering。固定负载与正确性条件，复测尾延迟、吞吐、错误率及资源代价。 配合 systematic-debugging（定位性能退化的首次差异）。 配合 database-engineering（核对查询与锁等待）。
- 服务可观测性 → service-observability。从关键用户路径定义指标和追踪，验证故障、告警恢复及脱敏字段。 配合 performance-engineering（分析延迟或饱和）。 配合 secure-development（核查遥测中的敏感数据）。
- 分布式系统与消息一致性 → distributed-systems。明确数据归属和失败窗口，以重复、乱序和崩溃重放核对最终副作用。 配合 backend-architecture（确定服务边界、权威数据源与业务约束）。 配合 database-engineering（设计唯一约束和收发件箱事务）。 配合 service-observability（设置积压、失效和恢复观测）。
- 多仓库与多模块协同 → multi-repo-delivery。核实依赖图和消费版本，计算变更传播、可并行批次与受阻节点。 配合 project-intelligence（逐仓定位清单、模块和构建入口）。 配合 contract-integration（检查版本组合）。 配合 git-delivery（各仓库独立提交与回退）。
- 旧系统迁移与架构演进 → architecture-evolution。先固定旧行为，拆分可逆迁移步骤，用对账、回退与退役标准控制切换。 配合 change-impact-analysis（核查外部消费者和数据依赖）。 配合 contract-integration（验证兼容窗口）。 配合 delivery-pipeline（设计灰度、停止和恢复流程）。

交付前验证结果。可复用的经验按维护技能去重、脱敏和复测。只读或不留存时跳过写入。
使用统计已关闭，无需记录。
