"""Build or check the personal skill catalog with Python 3 and PyYAML."""
import argparse
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]


def catalog(root):
    lines = ["# 个人技能索引", "", "由 `scripts/index.py` 根据技能定义生成。", ""]
    skills = root / "skills"
    if not skills.is_dir():
        raise ValueError(f"找不到技能目录 {skills}")
    for folder in sorted(skills.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        entry = folder / "SKILL.md"
        text = entry.read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
        if not match or not text[match.end():].strip():
            raise ValueError(f"{entry} 缺少 YAML 头或正文")
        data = yaml.safe_load(match[1])
        name = folder.name
        if (not isinstance(data, dict) or data.get("name") != name
                or len(name) > 63 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)):
            raise ValueError(f"{entry} 技能名无效或与目录不符")
        desc = data.get("description")
        if (not isinstance(desc, str) or not desc.strip() or len(desc) > 1024
                or "<" in desc or ">" in desc or desc.startswith("[TODO:")):
            raise ValueError(f"{entry} 描述缺失、未完成、过长或含尖括号")
        lines.append(f"- [{name}](skills/{name}/SKILL.md) — {' '.join(desc.split())}")
    if (root / "config/manifest.yaml").exists():
        from route import workflows
        from usage import enabled, OUTCOMES
        rows = workflows(root)
        lines += ["", "## 选择与协作", "",
                  f"共 {len(rows)} 个入口。按交付对象选择主技能，逐项核对权限与排除项。只读、只要计划、不留存或仅审查时遵守对应边界。私有或离线任务禁止公开检索，包括点名技能。",
                  "",
                  "- 先读主技能，再按需读协作入口和相关章节。避免沿交叉引用递归加载。相同环节只做一次。",
                  "- 续做先核对工作区和交接。参考开发先核实证据与未知项。新建工程确认独立目标。变更前后核对消费者。",
                  "- 以目标模块的技术栈选择语言技能。按需补充架构、UI、数据库、测试与审查。构建、验证和实际发布分别报告。",
                  "- 跨仓变更核对新旧依赖图。综合验收用 project-acceptance 对照修订、用户结果与实际证据，未验范围单列。",
                  "- [长期项目里程碑](skills/project-acceptance/references/milestone.md)串联任务恢复、依赖复验和交付判断。严格验收须核对每项结果和已验任务的计划摘要。验收通过不自动发布。",
                  "- [Rust 桌面开发](skills/rust-engineering/references/gui.md)包括框架选型、事件循环与原生样例。按任务选读[直接调用复核](skills/change-impact-analysis/references/calls.md)、[故障复现](tests/FAULTS.md)或[集成练习](tests/PROJECTS.md)。",
                  "- [协作条件](config/workflows.yaml)按任务查阅。用脱敏短语运行 scripts/route.py，私有或离线任务加 --offline，按需用 --stack 和 --json。工具只预览候选，最终以完整需求为准。"]
        lines += ["", "交付前验证结果。可复用的经验按维护技能去重、脱敏和复测。只读或不留存时跳过写入。"]
        if enabled(root):
            lines.append("允许留存且可写时，每项实际使用的个人技能按本任务最终结果计一次。运行库内 "
                         "`scripts/usage.py --record 技能名 结果`，结果限 " +
                         "、".join(OUTCOMES) + "。失败时跳过。")
        else:
            lines.append("使用统计已关闭，无需记录。")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅检查，不写入")
    args = parser.parse_args()
    target = ROOT / "INDEX.md"
    content = catalog(ROOT)
    if target.exists() and target.read_text(encoding="utf-8") == content:
        print("技能索引已同步")
    elif args.check:
        sys.exit("技能索引需要更新")
    else:
        from tempfile import NamedTemporaryFile
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=ROOT, delete=False) as out:
            out.write(content)
        Path(out.name).replace(target)
        print("已更新技能索引")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        sys.exit(str(exc))
