"""Read-only Git/OCR scope report. Only explicitly confirmed paths count as reviewed."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

from releases import ROOT, artifact, settings, verify


def summarize(preview, git_paths, reviewed=()):
    selected = {f["path"] for f in preview["reviewable_files"]}
    excluded = {f["path"]: f["exclude_reason"] for f in preview["excluded_files"]}
    if (selected.intersection(excluded) or len(selected) != preview["reviewable_count"]
            or len(excluded) != preview["excluded_count"]
            or len(selected) + len(excluded) != preview["total_files"]):
        raise ValueError("OCR 清单计数不一致，无法计算覆盖率")
    scope = set(git_paths) | selected | set(excluded)
    missing = scope - selected - set(excluded)
    done = set(reviewed)
    if done - scope:
        raise ValueError(f"已审文件不在本次范围内 {sorted(done - scope)}")
    # Keep the denominator conservative if Git and OCR disagree (e.g. a rename).
    def rate(count):
        return round(100 * count / len(scope), 2) if scope else None

    return {
        "mode": preview["mode"], "total_files": len(scope),
        "ocr_selected": len(selected), "ocr_percent": rate(len(selected)),
        "excluded_reasons": dict(Counter(excluded.values())),
        "git_only": sorted(missing), "ocr_only": sorted(scope - set(git_paths)),
        "supplemental": sorted(scope - selected),
        "reviewed_files": len(done), "reviewed_percent": rate(len(done)),
        "remaining": sorted(scope - done),
        "files": [{"path": p, "selection": "selected" if p in selected else excluded.get(p, "git_only"),
                   "reviewed": p in done} for p in sorted(scope)],
    }


def report(scope=(), reviewed=()):
    cfg = settings()["open-code-review-delegate"]
    ocr = ROOT / ".runtime" / artifact("open-code-review-delegate", cfg)[0]
    verify(ocr, cfg["sha256"])
    preview = json.loads(subprocess.check_output(
        [ocr, "delegate", "preview", "--format", "json", *scope], cwd=ROOT, timeout=60))

    def paths(*args):
        data = subprocess.check_output(["git", "--no-pager", *args], cwd=ROOT, timeout=30)
        return {item.decode("utf8") for item in data.split(b"\0") if item}

    flags = ["--name-only", "--no-ext-diff", "--no-textconv", "-z"]
    if preview["mode"] == "commit":
        files = paths("show", "--format=", "--diff-merges=first-parent", *flags, preview["commit"], "--")
    elif preview["mode"] == "range":
        files = paths("diff", *flags, preview["merge_base"], preview["to"], "--")
    elif preview["mode"] == "workspace":
        files = paths("diff", *flags, "HEAD", "--") | paths("ls-files", "--others", "--exclude-standard", "-z")
    else:
        raise ValueError("无法识别审查范围")
    return summarize(preview, files, reviewed)


def summary(data):
    def pct(value):
        return f"{value:.2f}%" if value is not None else "无变更"
    return (f"变更 {data['total_files']}，OCR 纳入 {data['ocr_selected']}（{pct(data['ocr_percent'])}），"
            f"需额外核对 {len(data['supplemental'])}，"
            f"已确认审阅 {data['reviewed_files']}（{pct(data['reviewed_percent'])}），"
            f"待审 {len(data['remaining'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--commit")
    mode.add_argument("--from", dest="base")
    parser.add_argument("--to")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--reviewed", nargs="+", default=[], help="本次实际读过的库内相对路径")
    args = parser.parse_args()
    if args.to and not args.base:
        parser.error("--to 需配合 --from")
    if any(ref and ref.startswith("-") for ref in (args.commit, args.base, args.to)):
        parser.error("引用不能以连字符开头")
    scope = []
    if args.commit:
        scope = ["--commit", args.commit]
    elif args.base:
        scope = ["--from", args.base, "--to", args.to or "HEAD"]
    try:
        result = report(scope, [Path(p).as_posix() for p in args.reviewed])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"无法生成覆盖报告，未回退到其他范围。{exc}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(summary(result))
        for row in result["files"]:
            print("已审" if row["reviewed"] else "待审", row["selection"], row["path"])


if __name__ == "__main__":
    main()
