"""Validate captured Compose or instrumentation output on stdin. Never contacts a host."""
import argparse
import json
import re
import sys


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate fields")
    return obj


def compose(text, project, services):
    if not project or not services:
        raise ValueError("supply the expected project and long-running services")
    expected = unique(services)
    rows = (json.loads(text, object_pairs_hook=unique) if text.lstrip().startswith("[")
            else [json.loads(v, object_pairs_hook=unique) for v in text.splitlines() if v.strip()])
    found = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("Service"), str):
            raise ValueError("invalid Compose row")
        key = row["Service"]
        if (row.get("Project") != project or key not in expected or key in found
                or not expected[key] or row.get("Image") != expected[key]
                or row.get("State") != "running" or row.get("Health") != "healthy"):
            return 0
        found[key] = True
    return len(found) if found.keys() == expected.keys() else 0


def android(text):
    """Accept a single complete AndroidJUnitRunner run with explicit start/end pairs."""
    pending, completed = set(), set()
    fields = {}
    final = []
    counts = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(("INSTRUMENTATION_FAILED", "INSTRUMENTATION_ABORTED", "FAILURES!!!",
                            "INSTRUMENTATION_RESULT: shortMsg=", "INSTRUMENTATION_RESULT: longMsg=")):
            return 0
        if line.startswith("INSTRUMENTATION_STATUS: "):
            key, _, value = line.removeprefix("INSTRUMENTATION_STATUS: ").partition("=")
            if key in ("class", "test", "numtests"):
                if key in fields or not value:
                    return 0
                fields[key] = value
        elif line.startswith("INSTRUMENTATION_STATUS_CODE:"):
            code = line.split(":", 1)[1].strip()
            key = (fields.get("class"), fields.get("test"))
            if None in key or final:
                return 0
            if "numtests" in fields:
                counts.append(int(fields["numtests"]))
            if code == "1" and key not in completed and key not in pending:
                pending.add(key)
            elif code == "0" and key in pending:
                pending.remove(key)
                completed.add(key)
            else:
                return 0
            fields = {}
        elif line.startswith("INSTRUMENTATION_CODE:"):
            final.append(line.split(":", 1)[1].strip())
    totals = re.findall(r"(?m)^\s*OK \((\d+) tests?\)\s*$", text)
    if (pending or fields or final != ["-1"] or totals != [str(len(completed))]
            or not counts or set(counts) != {len(completed)}):
        return 0
    return len(completed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["compose", "android"])
    parser.add_argument("--exit-code", type=int, required=True)
    parser.add_argument("--minimum", type=int, default=1)
    parser.add_argument("--project")
    parser.add_argument("--service", action="append", nargs=2, metavar=("SERVICE", "IMAGE"))
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(4194305)
        if len(raw) > 4194304 or args.minimum < 1:
            raise ValueError("size or minimum")
        text = raw.decode("utf-8-sig")
        if args.kind == "android" and (args.project or args.service):
            raise ValueError("wrong mode")
        count = android(text) if args.kind == "android" else compose(text, args.project, args.service)
    except (ValueError, RecursionError):
        parser.error("检查报告、范围、格式和数量，输入限 4 MiB")
    ok = args.exit_code == 0 and count >= args.minimum
    print(json.dumps(dict(kind=args.kind, ok=ok, verified=count if ok else 0)))
    sys.exit(int(not ok))
