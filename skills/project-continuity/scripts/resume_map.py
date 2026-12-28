"""Bind project-owned evidence nodes to selected files and propagate changes."""
import argparse
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
files = runpy.run_path(str(HERE / "baseline.py"))
graph = runpy.run_path(str(HERE.parents[1] / "multi-repo-delivery/scripts/batches.py"))
KINDS = {"requirement", "decision", "table", "api", "symbol", "component", "check"}


def structure(nodes, *, frozen=False):
    if not isinstance(nodes, dict) or not 1 <= len(nodes) <= 100:
        raise ValueError("需要 1 至 100 个节点")
    edges = {}
    for key, row in nodes.items():
        if (not isinstance(key, str) or not re.fullmatch(r"[a-z]+:[A-Za-z0-9_./-]{1,120}", key)
                or key.split(":")[0] not in KINDS
                or not isinstance(row, dict) or set(row) != {"files", "needs"}):
            raise ValueError("节点需要类别、标识、files 与 needs")
        selected = row["files"]
        if (not isinstance(selected, dict if frozen else list) or not selected
                or any(not isinstance(p, str) or Path(p).as_posix() != p or not p or Path(p).anchor
                       or any(part.startswith(".") or ":" in part for part in Path(p).parts) for p in selected)
                or len(set(selected)) != len(selected)):
            raise ValueError("每个节点至少关联一个规范相对路径，使用 /")
        if frozen and any(v is not None and (not isinstance(v, str) or not re.fullmatch("[0-9a-f]{64}", v))
                          for v in selected.values()):
            raise ValueError("文件摘要格式错误")
        edges[key] = row["needs"]
    graph["reverse"](edges)
    return edges


def snapshot(root, nodes):
    edges = structure(nodes)
    selected = sorted({name for row in nodes.values() for name in row["files"]})
    sample = files["baseline"](root, selected, files_only=True)
    packed = {k: {"files": {p: sample["files"][p] for p in sorted(row["files"])},
                  "needs": sorted(edges[k])} for k, row in nodes.items()}
    return {"schema": 1, "workspace": sample["workspace"], "nodes": packed}


def review(previous, current):
    if (type(previous.get("schema")) is not int or previous["schema"] != 1
            or type(current.get("schema")) is not int or current["schema"] != 1
            or previous["workspace"] != current["workspace"]):
        raise ValueError("项目身份或版本不符")
    before, after = previous["nodes"], current["nodes"]
    prior = structure(before, frozen=True)
    live = structure(after, frozen=True)
    missing = sorted(k for k, v in after.items() if None in v["files"].values())
    changed = sorted(k for k in before.keys() & after.keys() if before[k]["files"] != after[k]["files"])
    report = graph["compare"](prior, live, set(changed) | set(missing))
    checks = sorted(k for k in live if k.startswith("check:") and k not in report["unaffected"])
    seeds = set(changed + missing + report["added"] + report["changed_dependencies"])
    paths = {}
    for key in checks:
        routes = [graph["explain"](live, key, dep) for dep in sorted(seeds)]
        paths[key] = min((p for p in routes if p), key=len, default=[])
    return dict(changed=changed, missing=missing, checks=checks, paths=paths,
                needs_review=bool(missing or report["removed"] or report["blocked"] or report["batches"]),
                **report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("map", type=Path)
    parser.add_argument("--previous", type=Path)
    ns = parser.parse_args()
    try:
        sample = snapshot(ns.root, graph["load"](ns.map))
        if ns.previous:
            result = review(graph["load"](ns.previous), sample)
        else:
            result = sample
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return int(result.get("needs_review", False))
    except (OSError, KeyError, TypeError, AttributeError, ValueError, RecursionError) as exc:
        parser.error(f"核对项目根、已选普通文件、清单和快照 ({type(exc).__name__})")


if __name__ == "__main__":
    raise SystemExit(main())
