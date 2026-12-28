"""Read-only milestone check for trusted Git workspaces and explicit local evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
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


def policy(tasks, plan, days):
    """Exclude changing progress and run data, retain the agreed delivery scope."""
    if type(days) is not int or not 1 <= days <= 36500:
        raise ValueError("scope")
    planning["summarize"](tasks)
    checks = acceptance["validate"](plan)
    # Check every rule before signing off a plan, even without results.
    acceptance["assess"](plan, {"revision": plan["revision"], "checks": {}})
    mapped = set()
    fixed = {}
    for name, task in tasks.items():
        ids = task.get("checks")
        if not planning["strings"](ids) or not ids or not set(ids) <= checks.keys():
            raise ValueError("task check mapping")
        mapped.update(ids)
        fixed[name] = {k: sorted(task[k]) for k in ("checks", "needs", "files")}
        for field in ("requirements", "decisions"):
            values = task.get(field, [])
            if not planning["strings"](values) or not all(acceptance["token"](v) for v in values):
                raise ValueError("invalid policy reference")
            if values:
                fixed[name][field] = sorted(values)
    if mapped != checks.keys():
        raise ValueError("unmapped check")
    payload = dict(version=1, checks=checks, tasks=fixed, max_age_days=days)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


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
    if policy(tasks, plan, args.max_age_days) != args.policy_sha256:
        raise ValueError("scope differs from approved policy")
    now = datetime.now(timezone.utc)
    progress = planning["summarize"](tasks, delta, max_age_days=args.max_age_days, now=now,
                                     policy_sha256=args.policy_sha256)
    required = acceptance["validate"](plan)
    observed = acceptance["validate"](results)
    reports = acceptance["unique"](args.junit)
    stale, digests = {}, {}
    age_or_revision = wrong_policy = False
    for key in required.keys() & observed.keys():
        item = observed[key]
        stamp = item.pop("executed_at", None)
        issues = planning["evidence_issues"](
            {"verified_at": stamp, "verified_revision": results["revision"]},
            current, args.max_age_days, now)
        if issues:
            age_or_revision = True
        # Check the scope captured by each run, including mixed batches and old records.
        if item.pop("policy_sha256", None) != args.policy_sha256:
            issues.append("policy")
            wrong_policy = True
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
    if age_or_revision:
        blockers.append("evidence_age_or_revision")
    if wrong_policy:
        blockers.append("evidence_policy")
    if not verdict["ok"]:
        blockers.append("checks")
    return dict(ok=not blockers, blockers=blockers, revision=current, evidence_issues=stale,
                progress=progress, acceptance=verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.argv[1:2] == ["--freeze"]:
        parser.add_argument("--freeze", nargs=2, metavar=("TASKS", "PLAN"))
        parser.add_argument("--max-age-days", required=True, type=int)
        args = parser.parse_args()
        try:
            print(policy(*(acceptance["load"](p) for p in args.freeze), args.max_age_days))
        except (ValueError, OSError, RecursionError):
            parser.error("检查预定任务、映射和计划")
        sys.exit(0)
    parser.add_argument("--policy-sha256", required=True, help="执行前独立保存的计划摘要")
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
        parser.error("核对预先冻结的计划摘要、可信 Git 根、已选文件、任务对应的必验项、日期和报告格式及摘要")
    print(json.dumps(result, sort_keys=True))
    sys.exit(int(not result["ok"]))
