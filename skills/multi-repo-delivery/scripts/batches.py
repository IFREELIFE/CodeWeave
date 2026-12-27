"""Offline impact batches for an explicit consumer -> prerequisites graph."""
import argparse
from collections import deque
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path


def unique(items):
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("重复节点")
    return result


def plan(graph, changed):
    if not isinstance(graph, dict) or not graph or not changed:
        raise ValueError("需要非空依赖图和变更节点")
    consumers = {name: set() for name in graph}
    for name, deps in graph.items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(deps, list)
                or any(not isinstance(d, str) or d not in graph for d in deps)
                or len(set(deps)) != len(deps)):
            raise ValueError("核对节点、缺失依赖和重复边")
        for dep in deps:
            consumers[dep].add(name)
    affected = set(changed)
    if not affected <= graph.keys():
        raise ValueError("变更节点未声明")
    pending = deque(affected)
    while pending:
        for item in consumers[pending.popleft()]:
            if item not in affected:
                affected.add(item)
                pending.append(item)

    # Other inputs are assumed to be available at the verified baseline.
    sort = TopologicalSorter({k: sorted(set(graph[k]) & affected) for k in sorted(affected)})
    cycle = []
    try:
        sort.prepare()
    except CycleError as err:
        cycle = err.args[1]
    batches = []
    while sort.is_active():
        ready = sorted(sort.get_ready())
        batches.append(ready)
        sort.done(*ready)
    blocked = affected.difference(*batches)
    return dict(batches=batches, cycle_example=cycle, blocked=sorted(blocked),
                unaffected=sorted(graph.keys() - affected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("changed", nargs="+")
    args = parser.parse_args()
    try:
        with args.graph.open("rb") as f:
            raw = f.read(2_097_153)
        if len(raw) > 2_097_152:
            parser.error("图超过 2 MiB")
        result = plan(json.loads(raw, object_pairs_hook=unique), args.changed)
    except (ValueError, OSError, RecursionError):
        parser.error("检查本地 JSON、节点名、变更节点和依赖完整性")
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(int(bool(result["blocked"])))
