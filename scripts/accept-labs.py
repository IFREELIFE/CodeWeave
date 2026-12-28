"""Verify an isolated copy of the engineering fixtures and assess actual local results."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests/labs"
assess = runpy.run_path(str(ROOT / "skills/project-acceptance/scripts/assess.py"))["assess"]


def revision(lab):
    if lab.is_relative_to(ROOT) or ROOT.is_relative_to(lab):
        raise ValueError("验收副本应位于独立目录")
    if not (lab / "node_modules").is_dir():
        raise ValueError("缺少验收依赖")
    files = sorted(p.name for p in SOURCE.iterdir() if p.is_file())
    if {p.name for p in lab.iterdir()} != {*files, "node_modules"}:
        raise ValueError("副本内容与演练清单不一致")
    digest = hashlib.sha256()
    for name in files:
        path = lab / name
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or info.st_size != (SOURCE / name).stat().st_size):
            raise ValueError("验收文件类型或大小不符")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if data != (SOURCE / name).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("验收副本版本不符")
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path, help="已核验的库外 tests/labs 副本，包含已准备的 Node 依赖")
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--kotlin-home", type=Path, required=True)
    args = parser.parse_args()
    lab = args.lab.resolve(strict=True)
    start = revision(lab)
    python = [sys.executable, "-I", "-B", "-X", "utf8"]
    cases = {
        "contract": ["node", "--test", "--test-reporter=junit", "contract.test.mjs"],
        "spring": [*python, "spring_check.py", "--java-home", args.java_home.resolve()],
        "orm": [*python, "orm_check.py"],
        "languages": [*python, "run.py", "--java-home", args.java_home.resolve(),
                      "--kotlin-home", args.kotlin_home.resolve()],
        "chrome": [*python, "browser_check.py", "--channel", "chrome"],
        "edge": [*python, "browser_check.py", "--channel", "msedge"],
    }
    rules = {k: dict(kind=k, minimum=1, source="summary") for k in cases}
    rules["contract"].update(minimum=4, source="junit", kind="node")
    observed, reports = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for key, cmd in cases.items():
            try:
                result = subprocess.run(cmd, cwd=lab, capture_output=True, timeout=360)
            except (OSError, subprocess.TimeoutExpired) as exc:
                print(key, type(exc).__name__, file=sys.stderr, flush=True)
                continue
            if result.returncode:
                print(key, "exit", result.returncode, "请单独复跑该项", file=sys.stderr, flush=True)
            row = {"kind": rules[key]["kind"], "evidence": key + "-" + hashlib.sha256(result.stdout).hexdigest()}
            if key == "contract":
                if not result.stdout:
                    continue
                row["exit_code"] = result.returncode
                reports[key] = Path(tmp) / "result.xml"
                reports[key].write_bytes(result.stdout)
            else:
                ok = result.returncode == 0 and result.stdout.startswith(b"PASS ")
                row.update(passed=int(ok), failed=int(not ok), skipped=0)
                if ok:
                    print(result.stdout.decode("utf8").strip(), file=sys.stderr, flush=True)
            observed[key] = row
        end = revision(lab)
        verdict = assess({"revision": start, "checks": rules}, {"revision": end, "checks": observed}, reports)
    print(json.dumps({"revision": start, **verdict}))
    return int(not verdict["ok"])


if __name__ == "__main__":
    sys.exit(main())
