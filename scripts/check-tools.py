"""Offline checks for the Windows personal skill library. No remote model calls."""
from releases import settings, artifact, verify
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
runtime = root / ".runtime"
config = settings()
ocr = runtime / artifact("open-code-review-delegate", config["open-code-review-delegate"])[0]
python = runtime / "reach/Scripts/python.exe"
public = root / "skills/agent-reach/scripts/public.py"


def run(*args, cwd=root, expected=0):
    result = subprocess.run(args, cwd=cwd, capture_output=True, timeout=40)
    if result.returncode != expected:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {result.stderr.decode('utf8', 'replace')[:300]}")
    return result.stdout


def check_tools():
    run(sys.executable, "-X", "utf8", root / "scripts/index.py", "--check")
    print("OK  skill index")
    for name in ("open-code-review-delegate", "agent-reach"):
        item = config[name]
        verify(runtime / artifact(name, item)[0], item["sha256"])
    if "v" + config["open-code-review-delegate"]["version"] not in run(ocr, "--version").decode().split():
        raise RuntimeError("OCR version mismatch")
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
    run(python, "-I", "-c", "import agent_reach, PIL, yt_dlp, bili_cli.auth, bilibili_api, sys\n"
        "from importlib.metadata import version\nraise SystemExit(version('agent-reach') != sys.argv[1])",
        config["agent-reach"]["version"])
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
    if sys.argv[1:] == ["--runtime-only"]:
        check_tools()
        sys.exit(0)
    run_args = [sys.executable, "-B", "-X", "utf8", root / "scripts/doctor.py", *sys.argv[1:]]
    sys.exit(subprocess.call(run_args))
