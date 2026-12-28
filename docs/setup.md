# 安装、验证和回退

## 准备 Windows 环境

安装 Git 2.41+、Python 3.11+（推荐 3.14 x64）、Node 22+ 和 Codex。使用本地 NTFS 目录。先核对下载来源、版本与脚本。可以把仓库克隆到任意持久目录，目录名称可包含中文和空格。基础接入在本机运行，首次下载源码和 Python 包需要网络。以下示例将依赖装在单独的虚拟环境。

```powershell
git clone https://github.com/IFREELIFE/CodeWeave.git "$HOME\CodeWeave"
Set-Location "$HOME\CodeWeave"
py -3 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --only-binary=:all: PyYAML==6.0.4
& $py -B -X utf8 scripts/install.py install
& $py -B -X utf8 scripts/install.py status
```

安装前自动核对清单、资源指纹、索引、路由、依赖和离线检索。安装器在用户目录的 `.agents/skills` 建立指向当前副本 skills 的目录联接，在 Codex 配置目录的 AGENTS.md 末尾追加带标记的规则。优先使用已有的非空 AGENTS.override.md，尊重 CODEX_HOME。不会改 config.toml、登录状态、模型设置或自动推送。关闭并重新打开 Codex 会话，在库外项目点名 `$project-intelligence` 做只读识别，确认实际发现。

- 已有手工接入时只运行 status。它核对当前目标和规则中的索引路径，不接管联接。普通目录、其他联接和被改过的托管块会阻止自动覆盖。需要共存时保留原目录并人工决定如何合并。
- 在临时目录试用可给以上每个命令追加 `--home "C:\Temp\CodeWeave trial"`，同时隔离 .agents 和 .codex。该目录不会自动成为桌面应用的用户目录。
- OCR 与 Agent Reach 另需 Windows x64 的[固定运行环境](../vendor/TOOLS.md)。给 install 或 switch 加 `--with-tools` 显式下载校验并安装，或先用 `scripts/restore.py` 预览，再用 `--apply` 恢复缺失项。已存在但不完整的环境需要先人工检查。恢复工具不会清空旧环境。
- 仅检查仓库时运行 `scripts/doctor.py --portable` 和 `scripts/run-tests.py --portable`，均用上例 Python 执行。后者不运行需要专属解释器的检索入口测试和检索模拟。完整本机验收另运行 `scripts/doctor.py --review --discovery` 与 `scripts/run-tests.py`。跨项目发现需要 Codex CLI。

## 更新和撤回

托管安装可将下一版本克隆到**另一个目录**。例如从原副本根目录运行下列命令，使用当前环境的 Python 对另一副本进行独立体检。

```powershell
git clone --branch v5.2.0 https://github.com/IFREELIFE/CodeWeave.git ..\CodeWeave-next
& $py -B -X utf8 ..\CodeWeave-next\scripts\install.py switch
& $py -B -X utf8 ..\CodeWeave-next\scripts\install.py status
```

需要回退时，在原副本根目录执行以下命令。

```powershell
& $py -B -X utf8 scripts/install.py switch
& $py -B -X utf8 scripts/install.py status
```

切换前核对发行页和提交号，保留旧副本。每个副本单独恢复所需的可选工具。始终使用同一个用户和 CODEX_HOME。若手工接入的库只想更新源码，先保留本地改动，再按常规 Git 流程合并。

从当前托管副本运行 `scripts/install.py uninstall` 可移除接入并保留源码、虚拟环境和用户原有规则。若规则块已变动或后面又追加了内容，先人工核对。不要通过联接删除文件。

## 维护者发版

1. 更新 VERSION、双语 README、CHANGELOG 与必要的技能索引。复跑上述检查。新增或升级 action 时从官方发布页复核固定提交及其权限。
2. 用 `scripts/preflight.py --staged --tag vX.Y.Z` 检查暂存树。提交后在干净工作区以 `--since origin/main --tag vX.Y.Z` 核对待推送历史。检查仅识别常见凭据和私有路径，另需人工审查文件、提交信息和邮箱。
3. 仅在获准发布时推送已验证提交。用带注释标签指向对应版本，核对远端 SHA 和只读 Windows CI。基于该标签发布 GitHub Release，列出变化、验证范围与已知限制。故障修复用新提交和新版本，不移动已发布标签。
