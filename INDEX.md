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
- [manage-personal-skills](skills/manage-personal-skills/SKILL.md) — 在 CodeWeave 创建、改进、查重、归档个人 Codex 技能，或检查技能索引和跨项目发现。适用于审查和维护个人技能库（skill 库、skills 库）、沉淀可复用流程。
- [modern-web-guidance](skills/modern-web-guidance/SKILL.md) — 开发或审查 HTML、CSS、浏览器端 JavaScript 和框架中的前端交互时，离线检索现代 Web 实践。适用于响应式布局、弹窗、表单、动画、无障碍、性能、浏览器兼容与旧网页改造。纯后端、构建配置、文案修改和普通问答无需触发。
- [multi-repo-delivery](skills/multi-repo-delivery/SKILL.md) — 协调多个仓库、工作区或包的依赖变更、受影响构建和版本发布顺序。输入是已核实依赖图，单仓库技术栈扫描用项目识别。
- [open-code-review-delegate](skills/open-code-review-delegate/SKILL.md) — 在 Git 项目审查代码、工作区、提交、分支差异或 PR。完整功能、大范围修改、重构以及权限、支付、数据处理逻辑改动完成后，在交付前主动使用。委托 Codex 审查，无需独立模型密钥。纯视觉评审由 UI 技能主导，仅改文案、颜色或格式可跳过，除非用户明确要求代码审查。
- [performance-engineering](skills/performance-engineering/SKILL.md) — 建立性能基线，定位 CPU、内存、I/O、排队与吞吐瓶颈，进行受控基准、负载测试和优化前后对照。单条 SQL 调优优先数据库工程。
- [project-acceptance](skills/project-acceptance/SKILL.md) — 对真实项目、功能里程碑或交付版本做综合验收。把需求对齐到修订、测试报告、实测范围和未验证项，核对 JUnit 与跨端证据，给出是否满足约定的结论。单纯编写测试、代码审查、生成计划或实际部署使用对应技能。
- [project-continuity](skills/project-continuity/SKILL.md) — 根据项目交接、实际分支和文件内容恢复进度。用于中断后接手、跨会话续做、检查过期记录和用户改动。初次拆解任务由项目规划负责。
- [project-creation](skills/project-creation/SKILL.md) — 从空目录或只读参考样例创建独立可运行的项目、服务、应用或命令行工具。含 Spring Boot + Vue、Axum、FastAPI、egui、Tauri + Vue、Android Compose 和多语言项目生成、验证与交接。仅分析、规划或改原工程时无需新建项目。
- [project-intelligence](skills/project-intelligence/SKILL.md) — 接手已有项目，识别技术栈、工作区、模块结构、入口、构建与测试方式，梳理真实调用关系。适用于多语言仓库和只读项目分析。简单改动、技术选型问答和从空目录创建工程无需全库扫描。
- [project-planning](skills/project-planning/SKILL.md) — 制定软件项目开发计划，按功能拆解任务、依赖和分阶段验收，记录基础交接或恢复上次项目进度后继续开发。适合长期或跨模块项目。单文件小修、通用问答、课程进度和单项测试策略无需触发。
- [python-engineering](skills/python-engineering/SKILL.md) — 实现 Python 包、CLI、异步服务和 FastAPI 接口，处理类型约束、隔离环境、事件循环与性能。单纯运行已有命令不触发。
- [reference-project-development](skills/reference-project-development/SKILL.md) — 从参考源码、文档、截图或演示提取行为，对比功能差异，独立跨栈实现同类产品并核对结果。只读对比不生成工程，原地修复沿用现有项目。
- [rust-engineering](skills/rust-engineering/SKILL.md) — 实现 Rust 库、CLI、异步服务和桌面 GUI（egui/eframe、iced、Slint、Tauri），解决借用与生命周期、Tokio 取消安全、工作区 feature 和性能问题。
- [secure-development](skills/secure-development/SKILL.md) — 防御性设计身份认证、访问控制、租户隔离、敏感数据处理、依赖和配置权限。用于应用安全加固与负向回归。
- [service-observability](skills/service-observability/SKILL.md) — 设计和排查结构化日志、指标、分布式追踪、告警及 SLO，核对日志隐私和告警可执行性。普通图表设计交给 UI 技能。
- [study-by-date](skills/study-by-date/SKILL.md) — 已有按日期安排的学习计划，用户报出日期想上当天的课，约定按日期上课或结合新试题调整进度时使用。普通日期问答、考试时间通知、日程提醒不触发。
- [systematic-debugging](skills/systematic-debugging/SKILL.md) — 排查程序报错、测试失败、偶发故障、并发重复写入、版本回归和异常行为。用最小复现和对照实验定位根因，并在获准修复时验证。只审查代码差异、只补测试或诊断有线连接时使用对应技能。
- [ui-ux-pro-max](skills/ui-ux-pro-max/SKILL.md) — 离线设计或评估 Web、移动和桌面界面的视觉系统。用于后台管理界面、仪表盘、电商、个人主页、页面改版、UI/UX 评审、配色、字体、图表、信息密度、主题及设计令牌。后台服务、系统架构、纯文案、单纯浏览器 API 或非界面图片创作无需触发。
- [vue-engineering](skills/vue-engineering/SKILL.md) — 实现 Vue 单文件组件、组合式逻辑、Pinia 状态、Vue Router 路由及 Vite 构建。视觉方案使用 UI 设计，纯浏览器规范交给 Web 指南。
- [windows-ethernet-check](skills/windows-ethernet-check/SKILL.md) — 在 Windows 上只读排查以太网未识别、协商速率异常、网口间歇断连。适用于热点与有线并用时单独验通有线，或比较直连、墙口和维修后复测。纯 Wi-Fi 信号问题无需触发。

## 选择与协作

共 34 个入口。按交付对象选择主技能，逐项核对权限与排除项。只读、只要计划、不留存或仅审查时遵守对应边界。私有或离线任务禁止公开检索，包括点名技能。

- 先读主技能，再按需读协作入口和相关章节。避免沿交叉引用递归加载。相同环节只做一次。
- 续做先核对工作区和交接。参考开发先核实证据与未知项。新建工程确认独立目标。变更前后核对消费者。
- 以目标模块的技术栈选择语言技能。按需补充架构、UI、数据库、测试与审查。构建、验证和实际发布分别报告。
- 跨仓变更核对新旧依赖图。综合验收用 project-acceptance 对照修订、用户结果与实际证据，未验范围单列。
- [长期项目里程碑](skills/project-acceptance/references/milestone.md)串联任务恢复、依赖复验和交付判断。严格验收须核对每项结果和已验任务的计划摘要。验收通过不自动发布。
- [Rust 桌面开发](skills/rust-engineering/references/gui.md)包括框架选型、事件循环与原生样例。按任务选读[直接调用复核](skills/change-impact-analysis/references/calls.md)、[故障复现](tests/FAULTS.md)或[集成练习](tests/PROJECTS.md)。
- [协作条件](config/workflows.yaml)按任务查阅。用脱敏短语运行 scripts/route.py，私有或离线任务加 --offline，按需用 --stack 和 --json。工具只预览候选，最终以完整需求为准。

交付前验证结果。可复用的经验按维护技能去重、脱敏和复测。只读或不留存时跳过写入。
使用统计已关闭，无需记录。
