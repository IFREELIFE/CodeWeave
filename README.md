# 我的 Codex 技能库

在任意本机项目打开新对话，Codex 会根据全局指令优先检索[个人技能索引](INDEX.md)。需要明确指定时，可输入 `$manage-personal-skills 检查技能库和索引是否一致`。

## 前端开发

可直接描述网页任务，也可以输入 `$modern-web-guidance 帮我检查这个弹窗的键盘操作和焦点恢复`。需要扫描整个项目时可说“检查旧的前端写法，只报告，不改代码”。[技能入口](skills/modern-web-guidance/SKILL.md) 使用本地 Node.js 22+ 与 [固定版本的离线资源](vendor/modern-web-guidance/UPSTREAM.md)。迁移技能库时请一起保留 `vendor/`。

## 代码审查和公开资料

- [委托审查](skills/open-code-review-delegate/SKILL.md) 可用 `$open-code-review-delegate 审查当前工作区，只报告不改代码`。本机 OCR 解析 Git 差异范围及规则，当前 Codex 负责审查。无需另配 OCR 模型密钥，仍消耗当前模型额度。交付前检查由技能指令触发，没有添加 Git 钩子。
- [公开资料](skills/agent-reach/SKILL.md) 可用 `$agent-reach 读取 V2EX 的 Python 节点最新三个帖子`。个人入口仅开放 GitHub、V2EX、B 站、YouTube 和网页五类只读操作。仅提交公开内容，网页检索会使用 Exa 或 Jina。联网受限时需要按当前环境授权。
- 在本目录运行 `py -3 -X utf8 scripts\check-tools.py` 可离线检查技能索引、新工具的版本和基本功能。需要 Python 3.11+ 和 PyYAML。若 Windows 启动器找不到 Python，请直接使用已安装的 Python 可执行文件。
- 两项工具的运行文件和临时状态位于 `.runtime/`，不进入 Git。上游说明及许可保留在 `vendor/`。更换电脑或回滚版本时，按[安装记录](vendor/TOOLS.md)恢复匹配的程序。

## 技能如何积累

1. 先按用途查重。有合适的技能就复用，个人流程有变化时更新原技能。
2. 有新的可复用流程时，参考[模板](templates/skill.md)写入 `skills/<英文短名>/SKILL.md`，保存后在任务中验证。只保留通用方法和个人偏好。
3. 在本目录运行下列命令生成并复核索引，依赖 Python 3 和 PyYAML。将实际变化记入[更新记录](CHANGELOG.md)，检查后用本地 Git 保存版本。

```powershell
py -3 -X utf8 scripts\index.py
py -3 -X utf8 scripts\index.py --check
git status --short
```

停用的技能放入 `archive/`，避免继续参与匹配。不要将原始对话、密钥、客户文件或私有项目内容写入本库。

## 本机接入

- 文件保存在 `D:\MySkills\skills`。Windows 目录联接 `%USERPROFILE%\.agents\skills` 指向这里。两处看到的是同一批文件，删除一处的技能也会影响另一处。
- 跨项目使用规则在 `%USERPROFILE%\.codex\AGENTS.md`。用户配置在 `%USERPROFILE%\.codex\config.toml`。这两个文件不在本库的 Git 历史里。
- 如果找不到技能，检查目录联接、索引和入口文件。可在库外目录用 PowerShell 运行下列命令，检查新会话是否加载个人技能和全局规则。浏览器云端或其他电脑需要单独接入本库。

```powershell
Get-Item "$HOME\.agents\skills" | Select-Object LinkType, Target
$context = codex debug prompt-input | Out-String
$context.Contains('manage-personal-skills:')
$context.Contains('每项任务先查个人技能库')
```
