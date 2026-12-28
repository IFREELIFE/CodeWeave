"""Build isolated Rust desktop samples and require explicit smoke completion."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APPS = {"egui": "workbench", "iced": "batch-iced", "slint": "batch-slint", "tauri": "batch-tauri"}


def check(source, cache, apps):
    with tempfile.TemporaryDirectory(prefix="cw-gui-") as tmp:
        for name, selected in (("gui", [a for a in apps if a != "egui"]),
                               ("desktop", [a for a in apps if a == "egui"])):
            if not selected:
                continue
            cwd = shutil.copytree(source / name, Path(tmp) / name, copy_function=shutil.copyfile,
                                  ignore=shutil.ignore_patterns("target", "dist", "node_modules", "icons"))
            if "tauri" in selected:
                web = cwd / "tauri"
                subprocess.run([shutil.which("pnpm") or "pnpm", "install", "--offline",
                                "--frozen-lockfile", "--ignore-scripts"], cwd=web, check=True, timeout=150)
                subprocess.run(["node", "build.mjs"], cwd=web, check=True, timeout=30)
            target = cache / ("gui6-target" if name == "gui" else "gui-build")
            flags = ["--locked", "--offline", "--target-dir", str(target)]
            packages = [arg for a in selected for arg in ("-p", APPS[a])]
            if name == "gui":
                packages += ["-p", "batch-model"]
            subprocess.run(["cargo", "test", *flags, *packages], cwd=cwd, timeout=1500, check=True)
            subprocess.run(["cargo", "build", *flags, *packages], cwd=cwd, timeout=1500, check=True)
            for app in selected:
                result = subprocess.run([target / "debug" / APPS[app], "--smoke"], cwd=cwd,
                                        check=True, capture_output=True, text=True, timeout=60)
                if "PASS " not in result.stdout:
                    raise RuntimeError(f"{app} exited without confirming its checks")
                print(result.stdout.strip(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", action="append", choices=APPS)
    parser.add_argument("--cache", type=Path, default=ROOT / ".runtime")
    args = parser.parse_args()
    check(ROOT / "tests", args.cache.resolve(), args.only or list(APPS))
