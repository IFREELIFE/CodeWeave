"""Run after pnpm install and mvn compile, with JDK 21+ and Maven."""
from pathlib import Path
import os
import shutil
import subprocess

root = Path(__file__).resolve().parent
subprocess.run([shutil.which("mvn") or "mvn", "compile", "dependency:build-classpath",
                "-Dmdep.outputFile=target/classpath.txt"], cwd=root, check=True)
cp = os.pathsep.join(["target/classes", (root / "target/classpath.txt").read_text().strip()])
subprocess.run(["java", "-cp", cp, "Check.java"], cwd=root, check=True, timeout=60)
