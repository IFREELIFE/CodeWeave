"""Read-only preflight for a new, separate project. Never creates or clears paths."""
import argparse
import json
import os
from pathlib import Path
import stat


def directory(path, *, required):
    if not str(path).strip() or ".." in Path(path).parts:
        raise ValueError("请提供明确目录，避免空路径或上级路径跳转")
    path = Path(path).absolute()
    for part in [*reversed(path.parents), path]:
        try:
            info = part.lstat()
        except FileNotFoundError:
            if required:
                raise
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("路径含符号链接或目录联接，请使用真实目录")
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("路径已被文件占用")
    return path.resolve(strict=required)


def check_target(target, references=()):
    dest = directory(target, required=False)
    for source in references:
        ref = directory(source, required=True)
        if dest.is_relative_to(ref) or ref.is_relative_to(dest):
            raise ValueError("目标目录与参考目录相同或互相包含")
    try:
        with os.scandir(dest) as entries:
            if next(entries, None) is not None:
                raise ValueError("目标目录非空，保留原文件。请使用新目录或按现有工程处理")
    except FileNotFoundError:
        return {"target": str(dest), "state": "absent"}
    return {"target": str(dest), "state": "empty"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--reference", action="append", default=[], help="只读参考工程目录，可重复提供")
    args = parser.parse_args()
    try:
        print(json.dumps(check_target(args.target, args.reference), ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
