"""Offline checks for the Windows personal skill library. No remote model calls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
runtime = root / ".runtime"
ocr = runtime / "ocr-1.15.2.exe"
python = runtime / "reach/Scripts/python.exe"
public = root / "skills/agent-reach/scripts/public.py"


def run(*args, cwd=root, expected=0):
    result = subprocess.run(args, cwd=cwd, capture_output=True, timeout=40)
    if result.returncode != expected:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {result.stderr.decode('utf8', 'replace')[:300]}")
    return result.stdout


def verify(file, digest):
    with file.open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected release file: {file}")


def check_tools():
    run(sys.executable, "-X", "utf8", root / "scripts/index.py", "--check")
    print("OK  skill index")
    verify(ocr, "1f9c646d9623c4250b714679387bfc743bde5754d70365687c380940038a35cd")
    verify(runtime / "agent-reach-1.6.3.zip", "6a6753a511f53756d61d197d93e77b385d49979e9dbca44f2c76257754ccf12f")
    print("OK  release hashes")
    with tempfile.TemporaryDirectory(prefix="review-check-") as tmp:
        run("git", "init", "-q", cwd=tmp)
        sample = Path(tmp) / "sample.py"
        sample.write_text("value = 1\n", encoding="utf-8")
        run("git", "add", "sample.py", cwd=tmp)
        run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "-c", "core.hooksPath=NUL", "commit", "-qm", "sample", "--no-gpg-sign", cwd=tmp)
        sample.write_text("value = 2\n", encoding="utf-8")
        preview = json.loads(run(ocr, "delegate", "preview", "--format", "json", cwd=tmp))
        result = json.loads(run(ocr, "delegate", "rule", "--format", "json", "--", "sample.py", cwd=tmp))
        if ([f["path"] for f in preview["reviewable_files"]] != ["sample.py"]
                or not any("sample.py" in g["files"] and g["rule"] for g in result["groups"])):
            raise RuntimeError("Missing review file or rules")
    print("OK  OCR delegation and rule matching")
    run(python, "-I", "-m", "pip", "--disable-pip-version-check", "check")
    run(python, "-I", "-c", "import agent_reach, PIL, yt_dlp, bili_cli.auth, bilibili_api\n"
        "from importlib.metadata import version\nraise SystemExit(version('agent-reach') != '1.6.3')")
    run(python, "-I", "-c", """
import subprocess, sys, os, runpy
runpy.run_path(sys.argv[1])['isolate']()
from agent_reach.runtime.sessions import session_env
env = dict(os.environ, **session_env('bili-cli'))
probe = subprocess.run([sys.executable, '-c', 'import browser_cookie3'], env=env, capture_output=True)
if probe.returncode == 0 or b'Agent Reach does not let tools read' not in probe.stderr:
    raise RuntimeError("Missing cookie guard")
""", public)
    for channel, action in [("bilibili", "subtitle"), ("youtube", "transcribe"),
                            ("github", "login"), ("reddit", "read")]:
        run(python, "-I", public, channel, action, "test", expected=2)
    run(python, "-I", public, "web", "read", "https://example.com/?private=test", expected=2)
    print("OK  Agent Reach dependencies and public-only boundaries")


if __name__ == "__main__":
    run_args = [sys.executable, "-B", "-X", "utf8", root / "scripts/doctor.py", *sys.argv[1:]]
    sys.exit(subprocess.call(run_args))
