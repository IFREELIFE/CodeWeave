# 审查与资料检索工具

## 项目识别、创建与规划资料

仅保留下列五份文档的指定行段，补入一级标题，整理段间空行与末尾换行。原文链接固定到所用提交，行号从 1 开始，含首尾。许可按来源保留，Feature Forge 沿用后端架构已登记的 Jeffallan 快照。校验值见 [vendor.sha256](../config/vendor.sha256)。

| 本地节选 | 固定原文 | 行号 | 许可 |
|---|---|---|---|
| [清单和版本](awesome-copilot/stack-detection.md) | [github/awesome-copilot](https://github.com/github/awesome-copilot/blob/72b50b3a8e3730d0d4f715cb8202740894414f74/skills/acquire-codebase-knowledge/references/stack-detection.md) | 7–42、84–97 | [MIT](awesome-copilot/LICENSE) |
| [调用链与测试](awesome-copilot/inquiry-checkpoints.md) | [github/awesome-copilot](https://github.com/github/awesome-copilot/blob/72b50b3a8e3730d0d4f715cb8202740894414f74/skills/acquire-codebase-knowledge/references/inquiry-checkpoints.md) | 7–32、53–60 | [MIT](awesome-copilot/LICENSE) |
| [项目类型与首项业务](project-scaffolding/working-slice.md) | [arjunprabhulal/agent-skills](https://github.com/arjunprabhulal/agent-skills/blob/42dd24080fce6d731d00e2a1134f398c3da4171b/skills/build/project-scaffolding/SKILL.md) | 20–31、51–73、102–106 | [MIT](project-scaffolding/LICENSE) |
| [独立验收与依赖](spec-kit/tasks-template.md) | [github/spec-kit](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/tasks-template.md) | 77–81、90–99、163–178 | [MIT](spec-kit/LICENSE) |
| [验收场景](jeffallan/feature-forge/references/acceptance-criteria.md) | [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills/blob/2a775921812cc1621a104c29adc2a72d0d243b9d/plugin/skills/feature-forge/references/acceptance-criteria.md) | 3–10、49–64 | [MIT](jeffallan/LICENSE) |

三个中文入口、静态识别和目标检查脚本、交接模板在本库维护。上游示例仅供参考。未安装原版技能、脚手架工具、执行钩子或工单集成。更新时逐段复核内容与许可，再同步行号、版本和本地指纹。变更 Jeffallan 快照时须一起核对验收场景。

## 设计与架构资料

- [UI/UX Pro Max 固定提交](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/6ee57c6a2942d0ab868b022229f5a20c306e9f9a) 的 LICENSE、src/ui-ux-pro-max/data、scripts 下的 search.py、core.py、design_system.py、reasoning_contract.py 和 preview.py 保存在 ui-ux-pro-max 下。入口原文与 references/pro-rules.md 来自 .claude/skills/ui-ux-pro-max，references/quick-reference.md 对应 src/ui-ux-pro-max/templates/base/quick-reference.md。保留 [MIT 许可](ui-ux-pro-max/LICENSE) 与数据来源。只从个人库 design.py 调用，预览模块仅作为固定源码保留。
- [Jeffallan 固定提交](https://github.com/Jeffallan/claude-skills/tree/2a775921812cc1621a104c29adc2a72d0d243b9d) 的 plugin/skills/architecture-designer 和 plugin/skills/api-designer 分别完整保存在 jeffallan 同名目录中，附 [MIT 许可](jeffallan/LICENSE)。两个模块合用个人入口 backend-architecture。

### 调试、测试与数据库参考资料

与后端架构共用上述固定提交和 MIT 许可。保留上游 `plugin/skills/<模块>/references/<文件>.md` 到 `jeffallan/<模块>/references/<文件>.md`。仅登记以下 13 份 Markdown。上游示例不代表执行授权。未引入新脚本、插件入口、依赖、钩子或服务配置。

| 个人入口 | 模块 | 文件名，省略 .md |
|---|---|---|
| systematic-debugging | debugging-wizard | common-patterns、strategies |
| automated-testing | test-master | unit-testing、integration-testing、e2e-testing |
| automated-testing | playwright-expert | selectors-locators、api-mocking、debugging-flaky |
| database-engineering | database-optimizer | query-optimization、index-strategies |
| database-engineering | sql-pro | database-design、dialect-differences、window-functions |

common-patterns 与 unit-testing 完整保留。其余只保留文件标题和本地可见的同名二级章节，依本地顺序拼接，末尾保留一个换行。排除了清表、调用共享重置接口、外部工具初始化等内容。涉及 DDL 和执行计划的示例只供离线分析，按入口要求复核方言、锁和副作用。

更新前核对同一提交的许可和全部所选章节，审查内容后再修改清单及相应文件的 SHA-256。四个个人入口共享同一上游提交，在线检查仅查询一次该仓库。体检对照入口链接、清单、界面提示和实际目录，防止文件遗漏或引入其他类型文件。

上述文件由 Git 直接跟踪。在独立副本中从相同提交恢复即可，不依赖运行目录中的安装暂存文件。更新时检查所选路径及其引用，对照 GitHub 提交树验证文件并重建相关指纹。复核只读参数、中文检索、对比度、API 示例与版本兼容，然后验证索引、体检、回归和库外发现。不要直接运行上游安装器覆盖个人入口。

## 恢复和升级

以下命令在库根目录运行，管理脚本需要独立的 Python 3.11+ 与 PyYAML。恢复环境优先用同版本 Python 3.14 x64。首先核对本机 Git 与 Node，迁移时另行核对 README 中的目录联接和全局指令。

```powershell
py -3.14 -X utf8 scripts\restore.py
py -3.14 -X utf8 scripts\restore.py --stage
py -3.14 -X utf8 scripts\restore.py --apply
```

三条命令按需选用。第一条只检查。第二条在 .runtime/recovery-* 下演练，保留独立结果。第三条只下载和重建缺失项，拒绝覆盖不匹配文件。后两种模式可能联网，执行前确认版本及依赖。若环境不完整，将旧目录留作备份后在原位置重建，虚拟环境不能直接搬移。工具按版本固定，Python 依赖按版本核对，未对每个依赖包逐一锁定下载哈希。

更新时先核对上游差异、依赖、许可、口令处理和网络请求。经审核的上游文件才可更新 config/vendor.sha256，格式为 SHA-256、小写十六进制、两个空格和相对路径，覆盖 vendor 下除本说明以外的文件。保留旧版快照，更新清单与个人入口，核对版本、运行体检、回归和库外发现。仅在全部通过时提交。回滚时从对应版本提交取回匹配的源文件、配置、指纹和依赖清单，再核对或恢复运行环境。不要覆盖未提交工作。

本次安装使用 Windows x64、Python 3.14 和 Git 2.56。保留上游说明用于核对版本，实际操作由个人库的两个入口控制。当前安装没有配置账号、模型服务、新的系统 PATH 或自动更新。

## Open Code Review

从 [v1.15.2 发布页](https://github.com/alibaba/open-code-review/releases/tag/v1.15.2) 取 `opencodereview-windows-amd64.exe`，保存到 `.runtime/ocr-1.15.2.exe`。本地只使用 delegate preview 和 delegate rule。保留[原版技能](open-code-review/open-code-review-delegate/SKILL.md)与 [Apache 2.0 许可](open-code-review/LICENSE)。

## Agent Reach

从 [v1.6.3 发布页](https://github.com/Panniantong/Agent-Reach/releases/tag/v1.6.3) 取 `agent-reach.zip`，保存到 `.runtime/agent-reach-1.6.3.zip`。不要用 PyPI 的同名包替代。保留[原版技能](agent-reach/skill/SKILL.md)、[依赖版本](agent-reach/dependencies-win-x64.txt)及 [MIT 许可](agent-reach/LICENSE)。

首次恢复时，先用 Get-FileHash 核对两个文件的 SHA-256 与 [技能清单](../config/manifest.yaml) 中的固定值及 GitHub 发布信息一致。然后在库根目录新建独立环境。

```powershell
py -3.14 -m venv .runtime\reach
& .\.runtime\reach\Scripts\python.exe -I -m pip --isolated install --only-binary=:all: --no-binary=qrcode-terminal --index-url https://pypi.org/simple -r vendor\agent-reach\dependencies-win-x64.txt .runtime\agent-reach-1.6.3.zip
py -3.14 -X utf8 scripts\check-tools.py
```

使用个人入口时，进程在系统临时目录下的 `MySkills-Reach-public-v2/` 中运行，使用独立的 HOME 和配置路径，不继承模型密钥、GitHub 登录令牌及用户浏览器配置。B 站搜索依赖 bilibili-cli 和 Pillow，并采用上游的浏览器 Cookie 读取阻断模块。需要账号的字幕、付费转录及其他平台均未开放。直接运行原版管理命令会绕过个人入口限制，还可能注册重复技能，因此不运行全局 setup。

升级时保留旧环境直到验证新版本的行为。重新核对 GitHub 发布校验值、上游许可、渠道与登录行为、检索依赖和审查命令格式，更新检查脚本后再切换。不同版本各自保留运行文件，不能仅靠切换 Git 提交还原它们。
