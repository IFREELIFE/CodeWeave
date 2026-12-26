"""Recover missing pinned runtime components. Default is a read-only plan."""
import argparse
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

from releases import ROOT, BUNDLES, artifact, check_environment, settings, vendor_check, verify


def acquire(dest, url, digest):
    if dest.exists():
        verify(dest, digest)
        return
    # No replacement, even when another restore completes during the download.
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        part = Path(tmp) / dest.name
        with urlopen(url, timeout=90) as source, part.open("xb") as out:
            while chunk := source.read(1024 * 256):
                out.write(chunk)
                if out.tell() > 128 * 1024 * 1024:
                    raise ValueError("发布文件超出大小限制")
        verify(part, digest)
        if sys.platform == "win32":
            part.rename(dest)  # Windows refuses to rename over an existing file.
        else:
            dest.hardlink_to(part)


def install(folder, archive):
    # venv launchers contain absolute paths. Build in its final, previously empty location.
    folder.mkdir(exist_ok=False)
    subprocess.run([sys.executable, "-I", "-m", "venv", folder], check=True, timeout=150)
    python = folder / "Scripts/python.exe"
    lock = ROOT / "vendor/agent-reach/dependencies-win-x64.txt"
    subprocess.run([python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "install",
                    "--only-binary=:all:", "--no-binary=qrcode-terminal", "--index-url", "https://pypi.org/simple",
                    "-r", lock, archive], check=True, timeout=480)
    check_environment(python)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="仅恢复缺失的发布文件与缺失的虚拟环境")
    mode.add_argument("--stage", action="store_true", help="在独立目录演练恢复，不替换当前环境")
    args = parser.parse_args()
    config = settings()
    vendor_check()
    active = ROOT / ".runtime"
    dest = active
    if args.stage or args.apply:
        active.mkdir(exist_ok=True)
        if active.resolve() != active:
            raise ValueError("运行目录不能为联接")
    if args.stage:
        dest = Path(tempfile.mkdtemp(prefix="recovery-", dir=active))
        print("独立验证目录", dest, flush=True)
    missing = []
    for name in BUNDLES:
        item = config[name]
        filename, url = artifact(name, item)
        target = dest/filename
        if args.stage and (active/filename).is_file():
            verify(active/filename, item["sha256"])
            shutil.copyfile(active/filename, target)
        if args.stage or args.apply:
            acquire(target, url, item["sha256"])
        if target.is_file():
            verify(target, item["sha256"])
            print("OK", filename)
        else:
            missing.append(filename)
        if name == "agent-reach":
            archive = target
    folder = dest / "reach"
    python = folder / "Scripts/python.exe"
    if not folder.exists() and (args.apply or args.stage):
        install(folder, archive)
    if python.is_file():
        print("OK Python packages", check_environment(python))
    else:
        missing.append("reach" if not folder.exists() else "reach 已存在但不完整，先保留并检查")
    if missing:
        print("缺失", ", ".join(missing))
        return 1
    print("运行环境已核对。切换版本前还需执行完整体检与回归。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
