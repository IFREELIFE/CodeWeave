"""Check the actual Git snapshot before publishing. Does not push or print secret values."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SENSITIVE = re.compile(r"(?i)(?:^|/)(?:\.runtime|\.codex|\.agents|\.aws|\.venv|__pycache__)(?:/|$)"
                       r"|(?:^|/)(?:\.env(?:\..*)?|id_rsa|id_ed25519|credentials\.json|auth\.json)$"
                       r"|\.(?:pfx|pem|key|p12|log|pyc)$")
SECRETS = re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
                     rb"|\b(?:gh[opusr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{30,}"
                     rb"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
                     rb"|https?://[^\s/:@]{1,80}:[^\s/@]{3,100}@"
                     rb"""|(?i:(?<!\w)["']?(?:api[_-]?key|access[_-]?token|secret[_-]?key|password)["']?\s*[:=]\s*"""
                     rb"""(?:["'][^"'\r\n\s]{16,}["']|[A-Za-z0-9+_./=-]{16,}(?=\s|$|[,}#])))""")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=90)


def inspect(name, data):
    if SENSITIVE.search(name):
        raise ValueError(f"私有路径 {name!r}")
    if SECRETS.search(data):
        raise ValueError(f"疑似凭据 {name!r}，请在本机复核")


def check(tree, seen, release=False, tag=None):
    objects = {}
    for line in git("ls-tree", "-r", "-z", tree).split(b"\0"):
        if not line:
            continue
        meta, raw = line.split(b"\t", 1)
        name = raw.decode()
        mode, kind, digest = meta.decode().split()
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"不允许打包链接或子模块 {name!r}")
        inspect(name, b"")
        objects[digest] = name
    fresh = [key for key in objects if key not in seen]
    if fresh:
        batch = git_with_input("".join(key + "\n" for key in fresh).encode())
        offset = 0
        for key in fresh:
            end = batch.index(b"\n", offset)
            oid, kind, size = batch[offset:end].decode().split()
            offset = end + 1
            length = int(size)
            if oid != key or kind != "blob" or offset + length >= len(batch):
                raise ValueError("Git 对象不完整")
            inspect(objects[key], batch[offset:offset + length])
            offset += length + 1
            seen.add(key)
    if release:
        def read(name):
            return git("show", tree + ":" + name).decode("utf8")
        version = read("VERSION").strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", version) or (tag and tag != "v" + version):
            raise ValueError("发布标签与 VERSION 不匹配")
        if not re.search(r"^## " + re.escape(version) + r" · ", read("CHANGELOG.md"), re.M):
            raise ValueError("缺少版本记录")
        for name in ("README.md", "README.en.md"):
            if "**v" + version + "**" not in read(name):
                raise ValueError(name + " 缺少当前版本")
        if not read("LICENSE").strip():
            raise ValueError("缺少许可")
    return len(objects)


def git_with_input(ids):
    return subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input=ids,
                          stdout=subprocess.PIPE, check=True, timeout=90).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="检查即将提交的索引快照")
    parser.add_argument("--since", help="另外扫描自指定基线以来的中间提交")
    parser.add_argument("--tag")
    args = parser.parse_args()
    if not args.staged and git("status", "--porcelain", "--untracked-files=all"):
        sys.exit("工作区不干净，请先核对改动")
    tree = (git("write-tree") if args.staged else git("rev-parse", "HEAD")).decode().strip()
    seen = set()
    if args.since:
        base = git("rev-parse", "--verify", "--end-of-options", args.since + "^{commit}").decode().strip()
        git("merge-base", "--is-ancestor", base, "HEAD")
        for oid in git("rev-list", base + "..HEAD").decode().splitlines():
            inspect("commit message", git("show", "-s", "--format=%B", oid))
            check(oid, seen)
    check(tree, seen, True, args.tag)
    print("PASS", tree, len(seen), "个 Git 文件对象通过常见凭据与路径筛查，发布元数据一致")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
