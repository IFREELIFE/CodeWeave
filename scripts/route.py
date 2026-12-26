"""Preview skill suggestions locally. Never run skills or log the input."""
import argparse
import re
import sys

import yaml

from releases import ROOT, settings


def workflows(root=ROOT):
    rows = yaml.safe_load((root / "config/workflows.yaml").read_text(encoding="utf8"))
    names = set(settings(root))
    titles = set()
    if not isinstance(rows, list) or not rows:
        raise ValueError("协作流程为空")
    for row in rows:
        title, primary, groups = row["title"], row["primary"], row["match"]
        follow = row.get("follow", {})
        if (not title or title in titles or primary not in names or primary in follow
                or not set(follow) <= names):
            raise ValueError(f"流程重名或技能引用有误 {title}")
        titles.add(title)
        if not isinstance(groups, list) or not groups:
            raise ValueError(f"缺少匹配条件 {title}")
        for words in [*groups, row.get("exclude", [])]:
            if not isinstance(words, list) or any(not isinstance(w, str) or not w.strip() for w in words):
                raise ValueError(f"匹配词有误 {title}")
        if any(not g for g in groups) or not all(isinstance(v, str) and v.strip()
                                                for v in [title, row["steps"], *follow.values()]):
            raise ValueError(f"条件或说明为空 {title}")
    return rows


def suggest(task, root=ROOT):
    rows = workflows(root)
    task = task.casefold()
    def hit(words):
        return any((re.search(r"(?<![a-z0-9])" + w + r"(?![a-z0-9])", task)
                    if w in ("pr", "git") else w.casefold() in task) for w in words)

    eligible = [r for r in rows if not hit(r.get("exclude", []))]
    names = settings(root)
    explicit = dict.fromkeys(n for n in re.findall(r"\$([a-z0-9-]+)", task) if n in names)
    if explicit:
        selected = []
        for name in explicit:
            row = next((r for r in eligible if r["primary"] == name), None)
            if row:
                selected.append(row)
            elif not any(r["primary"] == name for r in rows):
                selected.append(dict(title="点名技能", primary=name, steps="核对入口和使用条件。"))
        return selected
    return [r for r in eligible if all(map(hit, r["match"]))]


def describe(row):
    text = f"{row['title']} → {row['primary']}。{row['steps']}"
    for name, when in row.get("follow", {}).items():
        text += f" 配合 {name}（{when.rstrip('。')}）。"
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", help="仅输入脱敏短语，也可通过标准输入提供")
    value = parser.parse_args().task
    matches = suggest(value if value is not None else sys.stdin.read(4096))
    if not matches:
        print("未命中预设流程，按索引和实际任务判断。")
    for row in matches:
        print(describe(row))


if __name__ == "__main__":
    main()
