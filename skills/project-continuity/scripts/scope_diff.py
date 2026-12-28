"""Compare two project-owned task plans without reading referenced business files."""
import argparse
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re
import runpy

progress = runpy.run_path(str(Path(__file__).resolve().parents[2] / "project-planning/scripts/progress.py"))
FIELDS = ("needs", "files", "checks", "requirements", "decisions")


def shape(tasks):
    progress["summarize"](tasks)
    fixed = {}
    for key, task in tasks.items():
        columns = {}
        for field in FIELDS:
            values = task.get(field, [])
            if (not progress["strings"](values) or (field in ("requirements", "decisions")
                    and any(not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", v) for v in values))):
                raise ValueError("invalid scope")
            columns[field] = sorted(values)
        fixed[key] = columns
    return fixed


def compare(previous, current):
    before, after = shape(previous), shape(current)
    removed = sorted(before.keys() - after.keys())
    reasons = {}
    for task in TopologicalSorter({k: row["needs"] for k, row in after.items()}).static_order():
        now = after[task]
        if task not in before:
            changes = ["added"]
        else:
            changes = [f for f in FIELDS if before[task][f] != now[f]]
        if any(dep in reasons for dep in now["needs"]):
            changes.append("dependency")
        if changes:
            reasons[task] = changes
    return dict(removed=removed, review=bool(reasons or removed), recheck=reasons)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous", type=Path)
    p.add_argument("current", type=Path)
    args = p.parse_args()
    try:
        result = compare(progress["load"](args.previous), progress["load"](args.current))
    except (ValueError, OSError, RecursionError):
        p.error("check task format and dependencies")
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(int(result["review"]))
