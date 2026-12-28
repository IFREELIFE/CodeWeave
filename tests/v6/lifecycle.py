"""Offline development rehearsal in disposable projects. Requires warmed dependencies."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SCAFFOLD = ROOT / "skills/project-creation/scripts/scaffold.py"
RESUME = ROOT / "skills/project-continuity/scripts/resume_map.py"
TOOLS = runpy.run_path(str(SCAFFOLD))
JAVA = TOOLS["JAVA"]


def run(folder, *cmd, expected=None):
    p = subprocess.run(cmd, cwd=folder, timeout=300, capture_output=True, encoding="utf8", errors="replace")
    output = p.stdout + p.stderr
    if expected is None and p.returncode == 0:
        return p.stdout
    if expected and p.returncode != 0 and expected in output:
        return output
    raise RuntimeError(f"{cmd[0]} unexpected exit {p.returncode}\n{output[-1250:]}")


def snapshot(folder, previous=None):
    cmd = [sys.executable, "-I", "-B", "-X", "utf8", RESUME, folder, "impact.json"]
    if previous:
        cmd.extend(["--previous", previous])
    p = subprocess.run(cmd, cwd=folder, timeout=30, capture_output=True, encoding="utf8", check=False)
    if p.returncode != (1 if previous else 0):
        raise RuntimeError("unexpected resume status " + p.stderr)
    return json.loads(p.stdout)


def prepare(name, folder):
    if name == "fastapi":
        return [sys.executable, "-B", "test_api.py"]
    if name == "egui":
        return ["cargo", "test", "--locked", "--offline", "--target-dir", ROOT / ".runtime/gui-build"]
    run(folder, shutil.which("pnpm") or "pnpm", "install", "--offline", "--frozen-lockfile", "--ignore-scripts")
    java = Path(os.environ["JAVA_HOME"]) / "bin"
    classpath = runpy.run_path(str(ROOT / "tests/labs/spring_check.py"))["classpath"]()
    classes = folder / "target/classes"
    static = classes / "static"
    shutil.copytree(folder / "ui", static)
    shutil.copyfile(folder / "node_modules/vue/dist/vue.runtime.esm-browser.prod.js",
                    static / "vue.runtime.esm-browser.prod.js")
    run(folder, "node", "--check", "ui/app.mjs")
    cp = os.pathsep.join([str(classes), *classpath])
    # Recompile the application, then run the HTTP client in Java source-file mode.
    return [java / "java", "-cp", cp, "Check.java"], [
        java / "javac", "--release", "21", "-proc:none", "-cp", cp, "-d", classes, JAVA]


def edit(folder, path, before, after):
    file = folder / path
    source = file.read_text("utf8")
    if source.count(before) != 1:
        raise ValueError(f"expected a unique anchor in {path}")
    file.write_text(source.replace(before, after), encoding="utf8")


CASES = {
    "spring-vue": (JAVA, "qty > available", "qty >= available", "inventory response 6",
                   "qty > available", "Check.java", '"/take?qty=0",', '"/take?qty=-1", "/take?qty=0",'),
    "fastapi": ("api.py", "units>=?", "units>?", "AssertionError: Tuples differ",
                "units>=?", "test_api.py", 'self.assertEqual(call("invalid", True)[0], 422)',
                'self.assertEqual(call("invalid", 0)[0], 422)\n            self.assertEqual(call("invalid", True)[0], 422)'),
    "egui": ("src/main.rs", "if n < 0 {", "if n <= 0 {", "tests::boundaries",
             "if n < 0 {", "src/main.rs", 'flag.store(true, Ordering::Relaxed);\n        assert_eq!(compute',
             'assert_eq!(compute("0", &flag).unwrap().peak, 0);\n        flag.store(true, Ordering::Relaxed);\n        assert_eq!(compute'),
}


def rehearse(name, folder):
    run(folder.parent, sys.executable, "-I", "-B", SCAFFOLD, name, folder)
    cmd = prepare(name, folder)

    def validate(fault=None):
        if name == "spring-vue":
            run(folder, *cmd[1])
            return run(folder, *cmd[0], expected=fault)
        return run(folder, *cmd, expected=fault)

    validate()
    saved = folder.parent / (name + ".json")
    saved.write_text(json.dumps(snapshot(folder)), encoding="utf8")
    path, before, broken, error, fixed, test, old_case, new_case = CASES[name]
    edit(folder, path, before, broken)
    report = snapshot(folder, saved)
    if report["checks"] != ["check:contract"] or "symbol:core" not in report["changed"]:
        raise RuntimeError("impact analysis missed the regression")
    validate(error)
    edit(folder, path, broken, fixed)
    edit(folder, test, old_case, new_case)
    if name == "spring-vue":
        edit(folder, test, "400, 409, 200, 200", "400, 400, 409, 200, 200")
        edit(folder, test, "i >= 6", "i >= 7")
    validate()
    updated = snapshot(folder)
    if updated == snapshot(folder.parent / name) and updated != json.loads(saved.read_text("utf8")):
        print(f"PASS {name} baseline, impact, detected failure, extended regression, stable snapshot", flush=True)
    else:
        raise RuntimeError("expected a consistent updated snapshot")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cw-resume-") as tmp:
        for preset in CASES:
            rehearse(preset, Path(tmp) / preset)
