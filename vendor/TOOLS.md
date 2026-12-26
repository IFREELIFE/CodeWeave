# 审查与资料检索工具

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
