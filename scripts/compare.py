"""Freeze, grade and compare matched coding trials. No model or network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "tests/comparison"
GROUPS = ("A", "B", "C")
METRICS = ("tool_calls", "elapsed_ms", "input_tokens", "output_tokens", "fixes",
           "new_defects", "unrelated_lines")
RULE = ("独立的封闭编程测验。只用本题提供的内容，不访问任何工具、项目或外部资料。"
        "如提供参考材料，仅使用其中适用的工程原则。交付 JSON 对象，将文件名映射为完整源码字符串。"
        "不得附带其他字段或说明。仅标准库。")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def write(path, data):
    with path.open("xb") as out:
        out.write(canonical(data) + b"\n")


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate JSON field")
        result[name] = value
    return result


def read(path):
    return json.loads(path.read_text("utf8"), object_pairs_hook=unique)


def suite(schema=2):
    if type(schema) is not int or schema not in (1, 2):
        raise ValueError("未知评测版本")
    names = ("pack.json", "judge.py", "events.rs")
    if schema == 2:
        names += ("judge_v6.py",)
    return {name: digest((SUITE / name).read_bytes().replace(b"\r\n", b"\n"))
            for name in names}


def prepare(folder, stable, candidate, seed, model, effort, isolation, rounds=1):
    if not 1 <= rounds <= 30 or not all(s.strip() for s in (model, effort, isolation)):
        raise ValueError("invalid conditions")
    if folder.exists():
        raise ValueError("请使用新目录，原轮次不能覆盖")
    pack = read(SUITE / "pack.json")
    if len(pack) != 8 or len({item["name"] for item in pack}) != 8:
        raise ValueError("expected eight distinct tasks")
    folder.mkdir(parents=True)
    plan = dict(schema=2, seed=seed, model=model, effort=effort, isolation=isolation,
                rounds=rounds, suite=suite(), groups=list(GROUPS), jobs=[])
    rng = random.Random(seed)
    for turn in range(1, rounds+1):
        tasks = rng.sample(pack, len(pack))
        for task in tasks:
            for arm in rng.sample(GROUPS, len(GROUPS)):
                rel = "skills/" + task["skill"] + "/SKILL.md"
                extra = "" if arm == "A" else ((stable if arm == "B" else candidate) / rel).read_text("utf8")
                prompt = RULE + "\n" + ("参考材料\n" + extra + "\n" if extra else "")
                prompt += "题目\n" + task["prompt"] + "\n必交文件 " + ", ".join(task["files"])
                number = f"{len(plan['jobs'])+1:04}"
                trial = folder / number
                trial.mkdir()
                (trial / "prompt.txt").write_bytes(prompt.encode())
                plan["jobs"].append(dict(id=number, arm=arm, case=task["name"], round=turn,
                                         files=task["files"], prompt=digest(prompt.encode()),
                                         material=digest(extra.encode())))
    write(folder / "plan.json", plan)
    return digest(canonical(plan))


def verify_plan(folder, expected):
    plan = read(folder / "plan.json")
    if digest(canonical(plan)) != expected or plan["suite"] != suite(plan["schema"]):
        raise ValueError("冻结摘要或题库不一致")
    tasks = {t["name"]: t for t in read(SUITE / "pack.json")}
    expected_set = {(r, k, a) for r in range(1, plan["rounds"]+1) for k in tasks for a in GROUPS}
    actual = {(j["round"], j["case"], j["arm"]) for j in plan["jobs"]}
    if not expected_set or expected_set != actual or len(actual) != len(plan["jobs"]):
        raise ValueError("任务未配对或重复")
    for idx, job in enumerate(plan["jobs"], 1):
        if job["id"] != f"{idx:04}" or job["files"] != tasks[job["case"]]["files"]:
            raise ValueError("样本字段不匹配")
        content = (folder / job["id"] / "prompt.txt").read_bytes()
        if digest(content) != job["prompt"]:
            raise ValueError("题面变化")
    return plan


def validate_metrics(metrics):
    if set(metrics) != set(METRICS):
        raise ValueError("缺少指标，未采集时使用 null")
    for value in metrics.values():
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("指标必须是非负整数或 null")


def telemetry(events, elapsed_ms):
    """Extract counters only. Errors and reasoning are not tool invocations."""
    turns = [e for e in events if e.get("type") == "turn.completed"]
    if len(turns) != 1 or any(e.get("type") == "turn.failed" for e in events):
        raise ValueError("需要一个完整的首次交付事件流")
    usage = turns[0].get("usage") or {}
    types = [e["item"]["type"] for e in events if e.get("type") == "item.completed"]
    operations = {"command_execution", "file_change", "mcp_tool_call", "web_search",
                  "collab_tool_call", "dynamic_tool_call"}
    unknown = set(types) - operations - {"reasoning", "error", "agent_message", "todo_list", "plan"}
    count = None if unknown or "agent_message" not in types else sum(t in operations for t in types)
    metrics = dict.fromkeys(METRICS)
    metrics.update(elapsed_ms=elapsed_ms, input_tokens=usage.get("input_tokens"),
                   output_tokens=usage.get("output_tokens"), tool_calls=count, fixes=0)
    validate_metrics(metrics)
    return metrics


def grade(folder, job, schema=2):
    answer = folder / job["id"] / "answer.json"
    if not answer.exists():
        return {"status": "missing", "checks": None, "answer": None}
    if answer.is_symlink() or answer.stat().st_size > 256000:
        raise ValueError("异常答卷")
    data = answer.read_bytes()
    sha = digest(data)
    try:
        files = json.loads(data.decode("utf8"), object_pairs_hook=unique)
        if isinstance(files, dict):
            for source in files.values():
                if isinstance(source, str):
                    source.encode("utf8")
    except (ValueError, RecursionError):
        return {"status": "invalid", "checks": 0, "answer": sha}
    if (not isinstance(files, dict) or set(files) != set(job["files"]) or
            any(not isinstance(v, str) or not v.strip() for v in files.values())):
        return {"status": "invalid", "checks": 0, "answer": sha}
    tool = {"contract": "node", "bug": "node", "gui": "rustc"}.get(job["case"])
    if tool and not shutil.which(tool):
        return {"status": "unverified", "checks": None, "answer": sha, "reason": "missing " + tool}
    judge = SUITE / ("judge.py" if schema == 1 else "judge_v6.py")
    with tempfile.TemporaryDirectory() as tmp:
        for name, source in files.items():
            if not re.fullmatch(r"[a-z]+[.](?:py|mjs|rs)", name):
                raise ValueError("文件名越界")
            (Path(tmp) / name).write_bytes(source.encode())
        try:
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", judge, job["case"]],
                                    cwd=tmp, capture_output=True, timeout=75)
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "checks": None, "answer": sha}
        report = result.stderr.decode("utf8", "replace").replace("\r", "")
        matches = re.findall(r"^(test_\w+) \(__main__\." + job["case"] +
                             r"\.test_\w+\) \.\.\. (ok|FAIL|ERROR)$", report, re.M)
        complete = len(matches) == len(set(a for a, _ in matches)) == 3 and "\nRan 3 tests in " in report
        checks = sum(status == "ok" for _, status in matches) if complete else None
        passed = checks == 3 and result.returncode == 0 and report.strip().endswith("\nOK")
        status = "passed" if passed else ("failed" if complete and result.returncode else "unverified")
    if digest(answer.read_bytes()) != sha:
        raise ValueError("答卷发生变化")
    return dict(status=status, checks=checks, answer=sha)


def summarize(rows):
    result = {}
    for arm in GROUPS:
        group = [row for row in rows if row["arm"] == arm]
        results = [row for row in group if row["status"] in ("passed", "failed", "invalid")]
        metrics = {}
        for key in METRICS:
            values = [r["metrics"][key] for r in group if r["metrics"][key] is not None]
            metrics[key] = dict(n=len(values), total=sum(values) if values else None)
        result[arm] = dict(planned=len(group), graded=len(results),
                           passed=sum(row["status"] == "passed" for row in results),
                           checks=sum(row["checks"] for row in results), metrics=metrics)
    paired = {}
    for left, right in [("A", "B"), ("A", "C"), ("B", "C")]:
        pairs = {}
        for row in rows:
            if row["status"] in ("passed", "failed", "invalid"):
                pairs.setdefault((row["round"], row["case"]), {})[row["arm"]] = int(row["status"] == "passed")
        delta = [x[right] - x[left] for x in pairs.values() if left in x and right in x]
        paired[right + "-" + left] = {"n": len(delta), "wins": delta.count(1), "ties": delta.count(0),
                                      "losses": delta.count(-1)}
    return dict(groups=result, paired=paired)


def receipt(folder, plan):
    evidence = {}
    for job in plan["jobs"]:
        for file in ("answer.json", "metrics.json"):
            path = folder / job["id"] / file
            if path.is_symlink() or (path.exists() and path.stat().st_size > 256000):
                raise ValueError("答卷或统计路径异常")
            evidence[job["id"] + "/" + file] = digest(path.read_bytes()) if path.exists() else None
    return digest(canonical([plan, evidence]))


def evaluate(folder, expected, received):
    plan = verify_plan(folder, expected)
    if receipt(folder, plan) != received:
        raise ValueError("交卷记录发生变化")
    rows = []
    for job in plan["jobs"]:
        path = folder / job["id"] / "metrics.json"
        metrics = read(path) if path.exists() else dict.fromkeys(METRICS)
        validate_metrics(metrics)
        rows.append(dict(**job, **grade(folder, job, plan["schema"]), metrics=metrics))
    if receipt(folder, verify_plan(folder, expected)) != received:
        raise ValueError("评分期间答卷或指标发生变化")
    return dict(frozen=expected, received=received, rows=rows, **summarize(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("prepare")
    init.add_argument("folder", type=Path)
    init.add_argument("--stable", required=True, type=Path)
    init.add_argument("--candidate", default=ROOT, type=Path)
    for flag in ("model", "effort", "isolation"):
        init.add_argument("--" + flag, required=True)
    init.add_argument("--seed", type=int, required=True)
    init.add_argument("--rounds", type=int, default=1)
    ingest = commands.add_parser("metrics", help="从 stdin 读取单次 CLI JSONL 事件，仅输出汇总计数")
    ingest.add_argument("--elapsed-ms", type=int, required=True)
    seal = commands.add_parser("seal")
    seal.add_argument("folder", type=Path)
    seal.add_argument("--frozen", required=True)
    score = commands.add_parser("grade")
    score.add_argument("folder", type=Path)
    score.add_argument("--frozen", required=True)
    score.add_argument("--received", required=True)
    score.add_argument("--reviewed", required=True, action="store_true")
    args = vars(parser.parse_args())
    command = args.pop("command")
    if command == "metrics":
        events = [json.loads(line, object_pairs_hook=unique) for line in sys.stdin if line.strip()]
        print(json.dumps(telemetry(events, args["elapsed_ms"])))
        return 0
    if command == "prepare":
        print(prepare(**args))
        return 0
    if command == "seal":
        print(receipt(args["folder"], verify_plan(args["folder"], args["frozen"])))
        return 0
    report = evaluate(args["folder"], args["frozen"], args["received"])
    print(json.dumps(report, ensure_ascii=False))
    return 0 if all(r["status"] == "passed" for r in report["rows"]) else 1


if __name__ == "__main__":
    sys.exit(main())
