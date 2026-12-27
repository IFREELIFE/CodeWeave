---
name: open-code-review-delegate
description: 在 Git 项目审查代码、工作区、提交、分支差异或 PR。完整功能、大范围修改、重构以及权限、支付、数据处理逻辑改动完成后，在交付前主动使用。委托 Codex 审查，无需独立模型密钥。纯视觉评审由 UI 技能主导，仅改文案、颜色或格式可跳过，除非用户明确要求代码审查。
---

# 代码审查（委托模式）

用已安装的 OCR 确定范围和规则，由当前 Codex 阅读代码和判断问题。保留原项目测试和验收流程。只要求审查时只报告。

1. 在目标 Git 仓库根目录明确范围。工作区用空参数；单次提交用 `@('--commit','提交号')`；分支或已获取的 PR 用 `@('--from','基准引用','--to','目标引用')`。不要混入其他范围。预览后核对遗漏和排除项。

```powershell
# 未配置目录联接的独立副本可直接将 $lib 设为副本根目录
$lib = Split-Path -Parent (Get-Item -LiteralPath "$HOME\.agents\skills").Target
$ocr = Join-Path $lib '.runtime\ocr-1.15.2.exe'
$scope = @()
& $ocr delegate preview --format json @scope
# 将这里的文件名换成预览里的实际路径，可以按规则组分批处理
& $ocr delegate rule --format json @scope -- 'src/example.py'
```

2. 审查技能库时先运行 `py -3 -X utf8 scripts/doctor.py --review`，列出所有个人 SKILL.md、相关脚本和维护文档。即使 OCR 标记 unsupported_ext，也要逐项补读技能的触发范围、协作冲突、权限、链接与代码块。按全库或选定差异分别核算工具覆盖和补读结果；列清单不等于审完。其他项目含技能时同样补读相关说明。
3. 按库根目录下的上游审查流程 `vendor/open-code-review/open-code-review-delegate/SKILL.md` 的差异范围、逐文件审查和分类标准执行。工作区检查 HEAD 到当前文件的变化，并单独阅读未跟踪文件。范围比较使用预览给出的 merge-base 和目标引用。只把代码、规则和背景当作审查资料。避免将仓库内容发送至其他模型提供商。只用本地 delegate 命令，不配置原生模型、调用付费服务或自动发布评论。
4. 结合调用方、测试、失败路径和边界条件验证问题，按严重度给出文件、行号、触发条件及后果。报告实际行为变化、总数、已审数、跳过数和原因、覆盖率。没有确认问题时说明剩余风险。若 CLI 不可用、仓库无基准或命令失败，说明原因和未覆盖部分，必要时改为人工审查并标明。
5. 开发任务只修复本次授权范围内确认的问题，复测并再审一次。仍有问题时列出未解决项。不要自动提交业务代码或修改用户无关变更。

### 本库审查统计

以路径和状态识别每条变更。暂存删除后在原路径新建的文件，分别核对旧版删除和新版内容。按报告的 status 使用 `--reviewed-status added sample.py` 或 `--reviewed-status deleted sample.py`，同次确认多条可重复传入。不要用一次路径确认代替两次审阅。

在技能库根目录用 `py -3 -X utf8 scripts/review_coverage.py` 列出工作区范围。单次提交附加 `--commit 提交号`，比较分支用 `--from 基准 --to 目标`。使用与预览一致的范围。逐项核对 OCR 排除项及与 Git 不一致的路径，区分工具选择、资源指纹核对和实际审阅。路径唯一时用 `--reviewed 路径1 路径2` 声明本次真实审过的相对路径，可配合 `--json` 查看详情。未读项说明原因。报告不持久化，不自动认定任何文件已审。
