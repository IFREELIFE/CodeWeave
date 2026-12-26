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
