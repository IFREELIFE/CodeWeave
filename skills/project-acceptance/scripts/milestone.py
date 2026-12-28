"""Read-only milestone check for trusted Git workspaces and explicit local evidence."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
acceptance = runpy.run_path(str(HERE / "assess.py"))
continuity = runpy.run_path(str(SKILLS / "project-continuity/scripts/baseline.py"))
planning = runpy.run_path(str(SKILLS / "project-planning/scripts/progress.py"))


def verify(args):
    root = args.root.absolute()
    record = args.baseline.absolute()
    if not record.is_relative_to(root):
        raise ValueError("baseline location")
    old = acceptance["load"](record)
    if not isinstance(old, dict):
        raise ValueError("baseline type")

    def scan():
        return continuity["baseline"](root, args.files, record=record, old_status=old.get("status"),
                                      shared=args.shared)

    first = scan()
    if not first.get("repository") or not first.get("head"):
        raise ValueError("Git revision required")
    current = continuity["revision"](first)
    changes = continuity["delta"](old, first)
    covered = sorted(k for k, v in first["files"].items() if v and old["files"].get(k))
    delta = dict(changes=changes, conflicts=first["conflicts"], covered=covered, revision=current)
    tasks, plan, results = (acceptance["load"](v) for v in (args.tasks, args.plan, args.results))
    now = datetime.now(timezone.utc)
    progress = planning["summarize"](tasks, delta, max_age_days=args.max_age_days, now=now)
    required = acceptance["validate"](plan)
    observed = acceptance["validate"](results)
    mapped = set()
    for task in tasks.values():
        checks = task.get("checks")
        if not planning["strings"](checks) or not checks or not set(checks) <= required.keys():
            raise ValueError("task check mapping")
        mapped.update(checks)
    if mapped != required.keys():
        raise ValueError("unmapped check")
    reports = acceptance["unique"](args.junit)
    stale, digests = {}, {}
    for key in required.keys() & observed.keys():
        item = observed[key]
        stamp = item.pop("executed_at", None)
        issues = planning["evidence_issues"](
            {"verified_at": stamp, "verified_revision": results["revision"]},
            current, args.max_age_days, now)
        if issues:
            stale[key] = issues
        if required[key].get("source") == "junit":
            digest = item.pop("report_sha256", None)
            if not isinstance(digest, str) or len(digest) != 64:
                raise ValueError("missing digest")
            digests[key] = digest
    verdict = acceptance["assess"](plan, results, reports, digests=digests)
    blockers = []
    if progress["review_workspace"] or changes or first != scan():
        blockers.append("workspace")
    if len(progress["verified"]) != len(tasks):
        blockers.append("tasks")
    if current != plan["revision"] or current != results["revision"]:
        blockers.append("revision")
    if stale:
        blockers.append("evidence_age_or_revision")
    if not verdict["ok"]:
        blockers.append("checks")
    return dict(ok=not blockers, blockers=blockers, revision=current, evidence_issues=stale,
                progress=progress, acceptance=verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "baseline", "tasks", "plan", "results"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--files", nargs="+", required=True, help="approved module-relative files")
    parser.add_argument("--shared", action="append", default=[])
    parser.add_argument("--max-age-days", required=True, type=int)
    parser.add_argument("--junit", nargs=2, action="append", default=[], metavar=("ID", "XML"))
    args = parser.parse_args()
    try:
        result = verify(args)
    except (ValueError, OSError, RecursionError, ET.ParseError, subprocess.TimeoutExpired):
        parser.error("核对可信 Git 根、已选文件、任务对应的必验项、日期和报告格式及摘要")
    print(json.dumps(result, sort_keys=True))
    sys.exit(int(not result["ok"]))
