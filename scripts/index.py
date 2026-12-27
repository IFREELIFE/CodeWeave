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
        from route import describe, workflows
        from usage import enabled, OUTCOMES
        lines += ["", "## 选择与协作", "",
                  "先由 Codex 读完整请求，确认权限、交付对象与排除项，逐项选择主技能，再读入口。只在需要时加入协作技能，同一环节只执行一次。候选脚本仅用于交叉检查。离线或私有任务禁止公开检索，含点名技能，检查时使用 --offline。按原始需求验收实际结果。", ""]
        lines.extend("- " + describe(row) for row in workflows(root))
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
