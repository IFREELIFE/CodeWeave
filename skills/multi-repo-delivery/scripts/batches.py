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


def reverse(graph):
    if not isinstance(graph, dict) or not graph:
        raise ValueError("需要非空依赖图")
    consumers = {name: set() for name in graph}
    for name, deps in graph.items():
        if (not isinstance(name, str) or not name.strip() or not isinstance(deps, list)
                or any(not isinstance(d, str) or d not in graph for d in deps)
                or len(set(deps)) != len(deps)):
            raise ValueError("核对节点、缺失依赖和重复边")
        for dep in deps:
            consumers[dep].add(name)
    return consumers


def closure(consumers, changed):
    affected = set(changed)
    pending = deque(affected)
    while pending:
        for item in consumers[pending.popleft()]:
            if item not in affected:
                affected.add(item)
                pending.append(item)
    return affected


def plan(graph, changed):
    consumers = reverse(graph)
    if not changed or not set(changed) <= graph.keys():
        raise ValueError("需要已声明的变更节点")
    return schedule(graph, closure(consumers, changed))


def schedule(graph, affected):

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
    blocked = affected - {item for batch in batches for item in batch}
    return dict(batches=batches, cycle_example=cycle, blocked=sorted(blocked),
                unaffected=sorted(graph.keys() - affected))


def explain(graph, source, target):
    """Shortest dependency path, including indirect edges. The graph is already validated."""
    if source not in graph or target not in graph:
        return []
    parent = {source: None}
    queue = deque([source])
    while queue:
        node = queue.popleft()
        if node == target:
            path = []
            while node is not None:
                path.append(node)
                node = parent[node]
            return path[::-1]
        for dep in sorted(graph[node]):
            if dep not in parent:
                parent[dep] = node
                queue.append(dep)
    return []


def compare(before, after, changed=(), forbidden=()):
    old, new = reverse(before), reverse(after)
    if not set(changed) <= old.keys() | new.keys():
        raise ValueError("未知变更节点")
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    rewired = {n for n in old.keys() & new.keys() if old[n] != new[n]}
    # Compare outgoing dependencies (not the sets of incoming consumers).
    revised = {n for n in old.keys() & new.keys() if set(before[n]) != set(after[n])}
    seeds = set(changed) | added | removed | revised
    prior = closure(old, seeds & old.keys())
    affected = closure(new, (seeds | prior) & new.keys())
    report = schedule(after, affected)
    breaches, resolved = [], []
    for source, target in forbidden:
        if source == target or not ({source, target} <= new.keys() or {source, target} <= old.keys()):
            raise ValueError("核实禁止依赖的两端")
        prior_path = explain(before, source, target)
        path = explain(after, source, target)
        if path:
            breaches.append({"path": path, "existing": bool(prior_path)})
        elif prior_path:
            resolved.append(prior_path)
    return dict(**report, added=sorted(added), removed=sorted(removed),
                changed_dependencies=sorted(revised), changed_consumers=sorted(rewired),
                before_impact=sorted(prior), violations=breaches, resolved=resolved)


def load(path):
    with path.open("rb") as f:
        raw = f.read(2_097_153)
    if len(raw) > 2_097_152:
        raise ValueError("图超过 2 MiB")
    return json.loads(raw, object_pairs_hook=unique)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("changed", nargs="*")
    parser.add_argument("--before", type=Path, help="旧版依赖图，自动纳入增删节点和依赖变化")
    parser.add_argument("--forbid", nargs=2, action="append", default=[], metavar=("FROM", "TO"),
                        help="配合 --before 检查禁止的传递路径，可重复")
    args = parser.parse_args()
    try:
        graph = load(args.graph)
        if args.before:
            result = compare(load(args.before), graph, args.changed, args.forbid)
        else:
            if args.forbid:
                parser.error("--forbid 需要 --before")
            result = plan(graph, args.changed)
    except (ValueError, OSError, RecursionError):
        parser.error("检查本地 JSON、节点名、变更节点和依赖完整性")
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(int(bool(result["blocked"] or result.get("violations"))))
