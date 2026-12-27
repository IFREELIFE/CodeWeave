"""Replay the local labs from an isolated copy with dependencies already installed."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

LAB = Path(__file__).resolve().parent
DATA = {"left": 1}


def run(*args, data=None):
    p = subprocess.run(args, cwd=LAB, input=data, capture_output=True, timeout=150)
    if p.returncode:
        raise RuntimeError(f"{Path(args[0]).name} failed: " +
                           (p.stdout + p.stderr).decode("utf8", "replace")[-1250:])
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--kotlin-home", type=Path, required=True)
    args = parser.parse_args()
    if (LAB.parent.parent / "skills" / "manage-personal-skills").exists():
        parser.error("请在临时目录的独立副本运行")
    if not __debug__:
        parser.error("需要启用断言")
    java = args.java_home.resolve() / "bin"
    kt = args.kotlin_home.resolve()
    with tempfile.TemporaryDirectory() as work:
        dest = Path(work)
        observations = {}
        run(java / "javac", "--release", "11", "-d", dest, "Stock.java")
        observations["java"] = run(java / "java", "-cp", dest, "Stock")
        coroutines = kt / "lib/kotlinx-coroutines-core-jvm.jar"
        run(java / "java", f"-Dkotlin.home={kt}", "-cp", kt / "lib/*",
            "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", "Stock.kt", "-classpath", coroutines,
            "-d", dest / "app.jar")
        cp = os.pathsep.join(str(p) for p in (dest / "app.jar", kt / "lib/kotlin-stdlib.jar", coroutines))
        observations["kotlin"] = run(java / "java", "-cp", cp, "StockKt")
        for task in ("test", "build"):
            run("cargo", task, "--locked", "--offline", "--target-dir", dest)
        observations["rust"] = run(dest / "debug/stock-check", "4")
        observations["python"] = run(sys.executable, "-I", "-B", "stock_api.py")
        run("cargo", "clippy", "--locked", "--offline", "--target-dir", dest, "--all-targets", "--", "-D", "warnings")
        run("node", "node_modules/typescript/bin/tsc", "--strict", "--target", "ES2022",
            "--module", "NodeNext", "stock.ts", "--outDir", dest)
        (dest / "package.json").write_text('{"type":"module"}', encoding="utf8")
        (dest / "check.mjs").write_bytes((LAB / "check.mjs").read_bytes())
        observations["js"] = run("node", dest / "check.mjs")
        for label, raw in observations.items():
            parsed = json.loads(raw)
            if parsed != DATA or type(parsed["left"]) is not int:
                raise ValueError(label)
        values = b"[" + b",".join(observations.values()) + b"]"
        run("node", dest / "check.mjs", "--consume", data=values)
        run("node", "node_modules/vue-tsc/bin/vue-tsc.js", "-p", "tsconfig.json")
        print(run("node", "verify-vue.mjs").decode("utf8").strip().splitlines()[-1])
        print("PASS", *observations, "-> TypeScript client")


if __name__ == "__main__":
    main()
