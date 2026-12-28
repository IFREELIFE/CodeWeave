"""Check one sanitized snapshot of exclusive locks or one ordered write trace."""
import argparse
from graphlib import CycleError, TopologicalSorter
import json
import re
import sys


def rows(raw):
    if len(raw) > 524288:
        raise ValueError("too large")
    records = []
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        if (not isinstance(data, list) or len(data) != 3 or len(records) >= 4096
                or not all(isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", s) for s in data)):
            raise ValueError("shape")
        records.append(data)
    if not records:
        raise ValueError("empty")
    return records


def locks(data):
    owner, waits = {}, {}
    for who, kind, name in data:
        if kind == "hold" and name not in owner:
            owner[name] = who
        elif kind == "wait" and who not in waits:
            waits[who] = name
        else:
            raise ValueError("not a single exclusive lock snapshot")
    unknown = sum(r not in owner for r in waits.values())
    graph = {w: [owner[r]] for w, r in waits.items() if r in owner}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        return dict(cycle=error.args[1], unknown=unknown, review=True)
    return dict(cycle=[], unknown=unknown, review=bool(unknown))


def writes(data):
    # The first column is an opaque tenant + command key, the third an attempt ID.
    events = {}
    conclusions = {}
    for i, (key, kind, attempt) in enumerate(data, 1):
        states = events.setdefault(key, {})
        state = states.get(attempt)
        if kind == "begin" and state is None:
            states[attempt] = kind
        elif kind in {"commit", "rollback", "replay"} and state == "begin":
            states[attempt] = kind
            if kind == "commit" and key in conclusions:
                conclusions[key].setdefault("second_commit", i)
            elif kind == "commit":
                conclusions[key] = {"first_commit": i}
            if kind == "replay" and key not in conclusions:
                raise ValueError("missing original commit")
        elif kind == "ack" and state in {"commit", "replay"}:
            states[attempt] = kind
        else:
            raise ValueError("inconsistent attempt")
    repeats = [v for v in conclusions.values() if "second_commit" in v]
    pending = sum(v in {"begin", "commit", "replay"} for r in events.values() for v in r.values())
    return dict(duplicate_commits=repeats, unresolved_attempts=pending, review=bool(repeats or pending))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["locks", "writes"])
    args = p.parse_args()
    try:
        result = (locks if args.mode == "locks" else writes)(rows(sys.stdin.buffer.read(524289)))
    except (ValueError, RecursionError):
        p.error("expected bounded JSON lines with consistent identifiers and transitions")
    print(json.dumps(result))
    sys.exit(int(result["review"]))
