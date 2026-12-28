"""Emit an opt-in working baseline for a few selected files. No writes or sync."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess


def validate(path):
    if ".." in path.parts:
        raise ValueError("拒绝上级跳转")
    for part in [*reversed(path.parents), path]:
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("请使用不含联接的真实路径")
    return path


def digest(path):
    try:
        info = validate(path).stat()
    except FileNotFoundError:
        return None
    if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode) or info.st_size > 8_388_608:
        raise ValueError("请选择独立的普通小文件")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def baseline(root, files, *, files_only=False, record=None, old_status=None, shared=()):
    root = validate(Path(root).absolute())
    if not root.is_dir() or not 1 <= len(files) <= 100:
        raise ValueError("需要项目目录和 1 至 100 个关键文件")
    result = {"workspace": hashlib.sha256(os.fsencode(root)).hexdigest(),
              "branch": None, "head": None, "status": None, "conflicts": None, "files": {}}
    def selected(base, file):
        rel = Path(file)
        if (rel.anchor or not rel.parts or any(p.startswith(".") or ":" in p for p in rel.parts)
                or rel.suffix.lower() in {".key", ".pem", ".env", ".pfx", ".p12"}):
            raise ValueError("只支持普通项目相对路径")
        return rel.as_posix(), digest(base / rel)

    result["files"] = dict(selected(root, file) for file in files)
    if shared and (files_only or len(shared) > 50):
        raise ValueError("公共文件需 Git 仓库，最多 50 个")
    if files_only:
        return result
    repo = next((p for p in (root, *root.parents) if os.path.lexists(p / ".git")), None)
    if repo is None:
        if shared:
            raise ValueError("无法定位公共文件所属仓库")
        return result
    validate(repo / ".git")
    result["repository"] = hashlib.sha256(os.fsencode(repo)).hexdigest()
    result["module"] = root.relative_to(repo).as_posix()
    if shared:
        result["shared"] = dict(selected(repo, file) for file in shared)
        if any(v is None for v in result["shared"].values()):
            raise ValueError("公共文件缺失，请核实依赖范围")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

    def git(*args, optional=False):
        p = subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                            "-c", "core.untrackedCache=false", *args], cwd=repo,
                           capture_output=True, timeout=15, env=env)
        if p.returncode and not (optional and p.returncode == 1):
            raise ValueError("无法核实本地 Git 状态")
        return p.stdout

    branch = git("symbolic-ref", "--quiet", "--short", "HEAD", optional=True)
    head = git("rev-parse", "--verify", "--quiet", "HEAD", optional=True)
    result["branch"] = branch.decode("utf8").strip() or "(detached)"
    result["head"] = head.decode("ascii").strip() or None
    status = git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames",
                 "--ignore-submodules=all")
    result["status"] = hashlib.sha256(status).hexdigest()
    # A first save can introduce one untracked file. Never hide a tracked edit or sibling.
    if record is not None and old_status and old_status != result["status"]:
        own = b"?? " + os.fsencode(record.relative_to(repo).as_posix())
        filtered = b"\0".join(row for row in status.split(b"\0") if row != own)
        if hashlib.sha256(filtered).hexdigest() == old_status:
            result["status"] = old_status
    result["conflicts"] = bool(git("ls-files", "-u", "-z"))
    return result


def revision(snapshot):
    fields = {k: v for k, v in snapshot.items() if k not in {"status", "conflicts"}}
    return hashlib.sha256(json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def delta(old, current):
    optional = {"repository", "module", "shared"}
    if (not isinstance(old, dict) or not isinstance(old.get("files"), dict)
            or old.keys() - optional != current.keys() - optional):
        raise ValueError("交接格式不符")
    if old["workspace"] != current["workspace"]:
        return ["workspace"]
    return sorted(k for k in current.keys() | old.keys() if k != "files" and current.get(k) != old.get(k)) + [
        "file:" + k for k in sorted(old["files"].keys() | current["files"].keys())
        if k not in old["files"] or k not in current["files"] or current["files"][k] != old["files"][k]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--shared", action="append", default=[], help="已获准核对的仓库根相对路径，可重复")
    parser.add_argument("--files-only", action="store_true", help="仅比对所选普通文件，不启动 Git")
    args = parser.parse_args()
    try:
        if args.previous:
            prev = validate(args.previous.absolute())
            info = prev.stat()
            if (not prev.is_relative_to(Path(args.root).absolute()) or not stat.S_ISREG(info.st_mode)
                    or info.st_nlink != 1 or info.st_size > 262144):
                raise ValueError("请使用项目内小型 JSON 记录")
            old = json.loads(prev.read_text(encoding="utf-8-sig"))
            if not isinstance(old, dict):
                raise ValueError("交接格式不符")
            now = baseline(args.root, args.files, files_only=args.files_only,
                           record=prev, old_status=old.get("status"), shared=args.shared)
            changes = delta(old, now)
            covered = sorted(k for k, value in now["files"].items()
                             if value is not None and old["files"].get(k) is not None)
            result = dict(changes=changes, conflicts=now["conflicts"], covered=covered)
            if now.get("repository"):
                result["revision"] = revision(now)
            print(json.dumps(result, ensure_ascii=False))
            raise SystemExit(int(bool(changes or now["conflicts"])))
        print(json.dumps(baseline(args.root, args.files, files_only=args.files_only, shared=args.shared),
                         ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
