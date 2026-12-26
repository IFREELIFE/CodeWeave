---
name: manage-personal-skills
description: 在 D:\MySkills 创建、改进、查重、归档个人 Codex 技能，或检查技能索引和跨项目发现。适用于把可复用流程沉淀为技能，以及维护个人库。
---

# 维护个人技能库

从 `D:\MySkills\INDEX.md` 按用途查重，必要时核对 `skills\` 下的实际定义。检查本次会话可用的系统、插件和项目技能。已有技能足够时直接复用。个人库只保存用户特有的流程和可复用的改进。

## 新建或修改

1. 确认触发条件、需要的输入和验收方式。优先完善最接近的个人技能。新建时参考 `templates\skill.md`，在 `skills\<英文短名>\SKILL.md` 写入最小可用流程。遵循可用的 skill-creator 指引。
2. 先保存，再读取并应用到当前任务。根据实际结果修正流程。只在确有复用价值时增加脚本、参考资料或模板。脚本使用非敏感样本测试。
3. 新增或归档时同步 `config/manifest.yaml` 的分类、来源、依赖和资源，保留其他条目。用 `scripts/doctor.py --review` 检查所有入口，补读 Markdown。用 `scripts/run-tests.py` 跑离线回归测试。从库根目录运行 `py -3 -X utf8 scripts\index.py` 更新索引，运行 `py -3 -X utf8 scripts\index.py --check` 复核。若可用，对改动的技能运行 skill-creator 的 `scripts\quick_validate.py`。在 `CHANGELOG.md` 简述日期、技能名、改动和验证情况。
4. 检查本次改动，排除原始对话、项目私有数据、密钥与临时文件。只将本次已验证的技能库改动纳入本地版本记录，保留用户其他改动。不向远程发布。

## 归档和排查

按用户要求停用时，先检查引用，再把对应目录移至 `archive\` 下的唯一名称，刷新索引并记录。归档目录不在个人技能扫描路径内。

若技能没有出现，检查 `$HOME\.agents\skills` 是否指向 `D:\MySkills\skills`，核对入口文件、同名技能及禁用设置。在其他目录的新会话复查。已有目录有内容时保留原文件，不直接覆盖。
