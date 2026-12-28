"""Run one or more independent boundary exercises using local toolchains only."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/stacks"
WEB = {"typescript", "vue"}


@dataclass(frozen=True)
class Exercise:
    source: str
    smoke: str
    # Each mutation changes one production operation. The checks stay unchanged.
    faults: dict[str, tuple[str, str]]


EXERCISES = {
    "java": Exercise("RequestScope.java", "bind", {
        "restore": ("else TENANT.set(saved);", "else TENANT.remove();"),
        "reuse": ("if (saved == null) TENANT.remove();", "if (saved == null) TENANT.set(id);"),
    }),
    "kotlin": Exercise("Requests.kt", "subscribe", {
        "replace": ('active.remove(key)', 'if (key != "first") active.remove(key)'),
        "teardown": ('owner.cancelAndJoin()', 'owner.cancel()'),
    }),
    "rust": Exercise("totals.rs", "ffi", {
        "invalid": ("unit < 0 || count == 0", "unit < 0"),
        "overflow": ("unit.checked_mul(i64::from(count))", "Some(unit.wrapping_mul(i64::from(count)))"),
    }),
    "python": Exercise("worker.py", "acquire", {
        "propagate": ("except asyncio.CancelledError:\n            raise", "except asyncio.CancelledError:\n            return"),
        "release": ("pool.release()", "pass"),
    }),
    "javascript": Exercise("records.mjs", "single", {
        "split": ("decoder.decode(chunk, { stream: true })", "chunk.toString('utf8')"),
        "truncated": ("fatal: true", "fatal: false"),
    }),
    "typescript": Exercise("patch.ts", "omit", {
        "falsy": ("delta.enabled ?? current.enabled", "delta.enabled || current.enabled"),
        "clear": ("delta.limit === undefined", "delta.limit == null"),
    }),
    "vue": Exercise("ssr.mjs", "render", {
        "isolation": ("const pinia = createPinia()", "const pinia = (render.shared ??= createPinia())"),
        "serialize": (r".replaceAll('<', '\\u003c')", ""),
    }),
}


def variant(spec, defect):
    source = (FIXTURES / spec.source).read_text("utf8")
    if defect:
        old, new = spec.faults[defect]
        if source.count(old) != 1 or new == old:
            raise ValueError(f"mutation anchor changed: {spec.source} {defect}")
        source = source.replace(old, new)
    return source


def execute(cwd, *args, build=False):
    result = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=120,
                            encoding="utf8", errors="replace")
    if build and result.returncode:
        detail = (result.stderr + result.stdout).strip()
        if len(detail) > 620:
            detail = detail[:390] + " ... " + detail[-220:]
        raise RuntimeError(f"{Path(args[0]).name} build failed: " + detail)
    return result


def dependencies(folder):
    pnpm = shutil.which("pnpm")
    if not pnpm:
        raise ValueError("pnpm 11 required for Vue and TypeScript")
    for name in ("package.json", "pnpm-lock.yaml"):
        shutil.copyfile(ROOT / "tests/labs" / name, folder / name)
    execute(folder, pnpm, "install", "--offline", "--frozen-lockfile", "--ignore-scripts", build=True)


def jvm(home, name):
    if home:
        return home.resolve(strict=True) / "bin" / (name + (".exe" if os.name == "nt" else ""))
    return name


def command(name, folder, java_home, kotlin_home):
    java = jvm(java_home, "java") if name in ("java", "kotlin") else None
    if name == "java":
        execute(folder, jvm(java_home, "javac"), "--release", "11", "RequestScope.java", build=True)
        return [java, "-cp", ".", "RequestScope"]
    if name == "kotlin":
        if not kotlin_home:
            raise ValueError("provide KOTLIN_HOME or --kotlin-home")
        kt = kotlin_home.resolve(strict=True)
        lib = kt / "lib"
        coroutines = lib / "kotlinx-coroutines-core-jvm.jar"
        execute(folder, java, f"-Dkotlin.home={kt}", "-cp", lib / "*",
                "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", "Requests.kt", "-classpath", coroutines,
                "-d", "app.jar", build=True)
        cp = os.pathsep.join(["app.jar", str(lib / "kotlin-stdlib.jar"), str(coroutines)])
        return [java, "-cp", cp, "RequestsKt"]
    if name == "rust":
        artifact = {"win32": "totals.dll", "darwin": "libtotals.dylib"}.get(sys.platform, "libtotals.so")
        execute(folder, "rustc", "--edition=2021", "--crate-type=cdylib", "totals.rs", "-o", artifact,
                build=True)
        return [sys.executable, "-I", "-B", FIXTURES / "quote.py", folder / artifact]
    if name == "python":
        return [sys.executable, "-I", "-B", "worker.py"]
    if name == "typescript":
        compiler = folder.parent / "node_modules/typescript/bin/tsc"
        execute(folder, "node", compiler, "--strict", "--exactOptionalPropertyTypes", "--noEmitOnError",
                "--target", "ES2022", "--module", "NodeNext", "patch.ts", build=True)
        return ["node", "patch.js"]
    return ["node", "--unhandled-rejections=strict", EXERCISES[name].source]


def validate(spec, defect, result):
    sequence = [spec.smoke, *spec.faults]
    if not defect:
        expected = sequence
        valid = result.returncode == 0
    else:
        expected = sequence[:sequence.index(defect)]
        valid = result.returncode != 0 and f"violation/{defect}" in result.stderr.split()
    if not valid or result.stdout.splitlines() != ["ok/" + key for key in expected]:
        message = f"{spec.source} {defect or 'control'} did not meet expected result"
        raise ValueError(message + "\n" + (result.stdout + result.stderr)[:530])


def exercise(name, base, java_home=None, kotlin_home=None):
    spec = EXERCISES[name]
    detected = []
    for defect in (None, *spec.faults):
        folder = base / (name + "-" + (defect or "control"))
        folder.mkdir()
        (folder / spec.source).write_text(variant(spec, defect), encoding="utf8")
        cmd = command(name, folder, java_home, kotlin_home)
        validate(spec, defect, execute(folder, *cmd))
        if defect:
            detected.append(defect)
    return dict(stack=name, smoke=spec.smoke, detected=detected, checks=1 + len(detected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack", action="append", choices=EXERCISES, help="repeat for a subset, default all")
    parser.add_argument("--java-home", type=Path, default=os.getenv("JAVA_HOME"))
    parser.add_argument("--kotlin-home", type=Path, default=os.getenv("KOTLIN_HOME"))
    args = parser.parse_args()
    names = list(dict.fromkeys(args.stack or EXERCISES))
    rows, errors = [], {}
    with tempfile.TemporaryDirectory(prefix="stack-check-") as tmp:
        base = Path(tmp)
        if WEB.intersection(names):
            try:
                dependencies(base)
            except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                errors.update({name: str(exc) for name in names if name in WEB})
        for name in names:
            if name in errors:
                continue
            try:
                rows.append(exercise(name, base, args.java_home, args.kotlin_home))
            except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                errors[name] = str(exc)
    print(json.dumps(dict(requested=names, passed=rows, failures=errors), ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
