# 审查与资料检索工具

本次安装使用 Windows x64、Python 3.14 和 Git 2.56。保留上游说明用于核对版本，实际操作由个人库的两个入口控制。当前安装没有配置账号、模型服务、新的系统 PATH 或自动更新。

## Open Code Review

从 [v1.15.2 发布页](https://github.com/alibaba/open-code-review/releases/tag/v1.15.2) 取 `opencodereview-windows-amd64.exe`，保存到 `.runtime/ocr-1.15.2.exe`。本地只使用 delegate preview 和 delegate rule。保留[原版技能](open-code-review/open-code-review-delegate/SKILL.md)与 [Apache 2.0 许可](open-code-review/LICENSE)。

## Agent Reach

从 [v1.6.3 发布页](https://github.com/Panniantong/Agent-Reach/releases/tag/v1.6.3) 取 `agent-reach.zip`，保存到 `.runtime/agent-reach-1.6.3.zip`。不要用 PyPI 的同名包替代。保留[原版技能](agent-reach/skill/SKILL.md)、[依赖版本](agent-reach/dependencies-win-x64.txt)及 [MIT 许可](agent-reach/LICENSE)。

首次恢复时，先用 Get-FileHash 核对两个文件的 SHA-256 与 [检查脚本](../scripts/check-tools.py) 中的固定值及 GitHub 发布信息一致。然后在库根目录新建独立环境。

```powershell
py -3.14 -m venv .runtime\reach
& .\.runtime\reach\Scripts\python.exe -I -m pip --isolated install --only-binary=:all: --no-binary=qrcode-terminal --index-url https://pypi.org/simple -r vendor\agent-reach\dependencies-win-x64.txt .runtime\agent-reach-1.6.3.zip
py -3.14 -X utf8 scripts\check-tools.py
```

使用个人入口时，进程在 系统临时目录下的 `MySkills-Reach-public-v2/` 中运行，使用独立的 HOME 和配置路径，不继承模型密钥、GitHub 登录令牌及用户浏览器配置。B 站搜索依赖 bilibili-cli 和 Pillow，并采用上游的浏览器 Cookie 读取阻断模块。需要账号的字幕、付费转录及其他平台均未开放。直接运行原版管理命令会绕过个人入口限制，还可能注册重复技能，因此不运行全局 setup。

升级时保留旧环境直到验证新版本的行为。重新核对 GitHub 发布校验值、上游许可、渠道与登录行为、检索依赖和审查命令格式，更新检查脚本后再切换。不同版本各自保留运行文件，不能仅靠切换 Git 提交还原它们。
