"""Score reviewed local submissions. No model calls. Run only on trusted code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

SUITE = Path(__file__).resolve().parents[1] / "tests/bench"
FILES = ("ledger.py", "latest.mjs", "frames.rs")


def fingerprint(folder, names):
    digest = hashlib.sha256()
    for name in names:
        path = folder / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 1 << 20:
            raise ValueError(name)
        digest.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


def completed(filename, stdout, stderr):
    """A successful exit without the expected individual tests is inconclusive."""
    out = stdout.replace(b"\r", b"").decode("utf8", "replace")
    err = stderr.replace(b"\r", b"").decode("utf8", "replace")
    if filename == "ledger.py":
        names = re.findall(r"^test_(\w+) \([^\n]+\) \.\.\. ok$", err, re.M)
        return (sorted(names) == ["different", "exact_replay", "invalid", "rollback", "same"]
                and "\nRan 5 tests in " in err and err.strip().endswith("\nOK"))
    if filename == "latest.mjs":
        names = re.findall(r"^ok \d+ - (.+)$", out, re.M)
        return (names == ["late and zero", "cancel then stale error", "throw and rejection",
                          "synchronous abort reentry"]
                and all(out.splitlines().count("# " + item) == 1 for item in
                        ("tests 4", "pass 4", "fail 0", "cancelled 0", "skipped 0", "todo 0")))
    if filename == "frames.rs":
        names = re.findall(r"^test (\w+) \.\.\. ok$", out, re.M)
        return (sorted(names) == ["chunked", "invalid", "max", "recovery", "zero"]
                and "test result: ok. 5 passed; 0 failed; 0 ignored;" in out)
    return False


def score(submission):
    start = time.monotonic()
    cases = [
        ("ledger.py", "ledger_check.py", [[sys.executable, "-I", "-B", "ledger_check.py", "-v"]]),
        ("latest.mjs", "latest_check.mjs", [["node", "--test", "--test-reporter=tap", "latest_check.mjs"]]),
        ("frames.rs", "frames_check.rs", [["rustc", "--edition=2021", "--test", "frames_check.rs",
                                           "-o", "verify.exe"], ["./verify.exe"]])
    ]
    suite_files = ["task.md", *(x[1] for x in cases)]
    version = fingerprint(SUITE, suite_files)
    source = fingerprint(submission, FILES)
    results = {}
    for filename, test, commands in cases:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve()
            shutil.copyfile(submission / filename, work / filename)
            shutil.copyfile(SUITE / test, work / test)
            for line in commands:
                if line[0].startswith("./"):
                    line[0] = str(work / line[0])
                try:
                    p = subprocess.run(line, cwd=work, capture_output=True, timeout=35)
                except (OSError, subprocess.TimeoutExpired):
                    results[filename] = "unverified"
                    break
                if p.returncode:
                    results[filename] = "failed"
                    break
            else:
                results[filename] = "passed" if completed(filename, p.stdout, p.stderr) else "unverified"
    if version != fingerprint(SUITE, suite_files) or source != fingerprint(submission, FILES):
        raise ValueError("changed during test")
    return dict(suite=version, source=source, modules=results,
                test_seconds=round(time.monotonic() - start, 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    parser.add_argument("--reviewed", required=True, action="store_true")
    args = parser.parse_args()
    report = score(args.submission.resolve(strict=True))
    print(json.dumps(report))
    sys.exit(int(set(report["modules"].values()) != {"passed"}))
