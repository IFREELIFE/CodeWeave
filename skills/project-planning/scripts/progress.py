"""Read a project-owned task graph and optional baseline delta. Execute nothing."""
import argparse
from datetime import datetime, timedelta, timezone
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re
import stat


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("记录含重名字段")
    return obj


def load(path):
    path = path.absolute()
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("需使用独立记录")
    if ".." in path.parts or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 1048576:
        raise ValueError("需使用小型普通文件")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def strings(items):
    return (isinstance(items, list) and all(isinstance(i, str) and i.strip() for i in items)
            and len(items) == len(set(items)))


def evidence_issues(row, revision, max_age_days, now):
    issues = []
    if max_age_days is not None or "verified_revision" in row:
        if not revision or row.get("verified_revision") != revision:
            issues.append("revision")
    if max_age_days is not None or "verified_at" in row:
        value = row.get("verified_at")
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value):
            return issues + ["timestamp"]
        try:
            when = datetime.fromisoformat(value)
        except ValueError:
            return issues + ["timestamp"]
        if when > now:
            issues.append("future")
        elif max_age_days is not None and now - when > timedelta(days=max_age_days):
            issues.append("expired")
    return issues


def summarize(tasks, delta=None, *, max_age_days=None, now=None, policy_sha256=None):
    if policy_sha256 is not None and (not isinstance(policy_sha256, str)
                                      or not re.fullmatch("[0-9a-f]{64}", policy_sha256)):
        raise ValueError("计划摘要格式错误")
    if max_age_days is not None and (type(max_age_days) is not int or not 1 <= max_age_days <= 36500):
        raise ValueError("证据有效天数应为 1 到 36500")
    now = now or datetime.now(timezone.utc)
    if not isinstance(tasks, dict) or not 1 <= len(tasks) <= 1000:
        raise ValueError("任务清单为空或过大")
    deps = {}
    for key, row in tasks.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or not isinstance(row, dict):
            raise ValueError("任务编号或任务记录错误")
        if (row.get("state") not in ("todo", "active", "verified", "blocked")
                or not strings(row.get("needs")) or not set(row["needs"]) <= tasks.keys()
                or not strings(row.get("files")) or not row["files"]
                or any(p.startswith("/") or "\\" in p or ":" in p or set(p.split("/")) & {"", ".", ".."}
                       for p in row["files"])):
            raise ValueError("检查状态、依赖与相对文件")
        required = {"verified": "evidence", "blocked": "reason"}.get(row["state"])
        if required and not (isinstance(row.get(required), str) and row[required].strip()):
            raise ValueError("已验证任务须附证据，受阻任务须附原因")
        deps[key] = row["needs"]
    if delta is not None and (not isinstance(delta, dict) or not strings(delta.get("changes"))
                              or "conflicts" not in delta or type(delta["conflicts"]) not in (bool, type(None))):
        raise ValueError("基线差异格式错误")
    changes = delta["changes"] if delta else []
    revision = delta.get("revision") if delta else None
    if revision is not None and (not isinstance(revision, str) or not re.fullmatch("[0-9a-f]{64}", revision)):
        raise ValueError("版本摘要格式错误")
    changed = {c[5:].casefold() for c in changes if c.startswith("file:")}
    mapped = {p.casefold() for row in tasks.values() for p in row["files"]}
    covered = delta.get("covered", []) if delta else []
    if not strings(covered):
        raise ValueError("基线文件清单错误")
    required = {p for row in tasks.values() if row["state"] in ("verified", "active") for p in row["files"]}
    missing = sorted(required - set(covered))
    review = (delta is None or bool(missing) or delta["conflicts"] is not False or bool(changed - mapped)
              or any(not c.startswith("file:") for c in changes))
    groups = {k: [] for k in ("verified", "recheck", "active", "ready", "blocked", "waiting")}
    done = set()
    reasons = {}
    for key in TopologicalSorter(deps).static_order():
        row = tasks[key]
        state = row["state"]
        waiting = not set(deps[key]) <= done
        if state == "verified":
            issues = evidence_issues(row, revision, max_age_days, now)
            if policy_sha256 is not None and row.get("verified_policy_sha256") != policy_sha256:
                issues.append("policy")
            if review:
                issues.append("workspace")
            if waiting:
                issues.append("dependency")
            if any(p.casefold() in changed for p in row["files"]):
                issues.append("changed")
            if issues:
                reasons[key] = issues
                state = "recheck"
            else:
                done.add(key)
        elif state != "blocked":
            state = "waiting" if review or waiting else ("ready" if state == "todo" else state)
        groups[state].append(key)
    return {"review_workspace": review, "missing_coverage": missing, "recheck_reasons": reasons,
            **{k: sorted(v) for k, v in groups.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--delta", type=Path)
    parser.add_argument("--max-age-days", type=int, help="要求所有已验任务与版本对应且在指定天数内验证")
    parser.add_argument("--policy-sha256", help="预存的严格里程碑计划摘要，范围不符的已验任务需要复验")
    args = parser.parse_args()
    try:
        report = summarize(load(args.tasks), load(args.delta) if args.delta else None,
                           max_age_days=args.max_age_days, policy_sha256=args.policy_sha256)
    except (ValueError, OSError, RecursionError):
        parser.error("检查记录格式、任务证据、变更范围和依赖环")
    print(json.dumps(report))
