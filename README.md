# 我的 Codex 技能库

在任意本机项目打开新对话，Codex 会根据全局指令优先检索[个人技能索引](INDEX.md)。需要明确指定时，可输入 `$manage-personal-skills 检查技能库和索引是否一致`。

## 前端开发

可直接描述网页任务，也可以输入 `$modern-web-guidance 帮我检查这个弹窗的键盘操作和焦点恢复`。需要扫描整个项目时可说“检查旧的前端写法，只报告，不改代码”。[技能入口](skills/modern-web-guidance/SKILL.md) 使用本地 Node.js 22+ 与 [固定版本的离线资源](vendor/modern-web-guidance/UPSTREAM.md)。迁移技能库时请一起保留 `vendor/`。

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
