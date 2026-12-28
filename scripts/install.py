"""Bind this checkout to one Codex profile. No Git checkout, overwrites or automatic downloads."""
import argparse
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MARKER = b"<!-- CodeWeave:begin "
END = b"<!-- CodeWeave:end -->"


def block(root, created):
    return (f"\n\n<!-- CodeWeave:begin {int(created)} -->\n## 每项任务先查个人技能库\n"
            f"先按用途查看 {root / 'INDEX.md'}，按需读取 {root / 'skills'} 中的 SKILL.md。"
            "只读取相关内容。遵守用户意图和项目权限，找不到时继续可行工作。"
            "不把私有项目、对话、凭据写入公共技能库，不自动发布。\n"
            "<!-- CodeWeave:end -->\n").encode()


def linklike(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0)
                                              & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def bind(target, link):
    if os.name == "nt":
        # Native junction, no shell interpolation or administrator privileges.
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def detach(path, expected):
    if not linklike(path) or path.resolve() != expected:
        raise ValueError("联接已变化，保留现状")
    if path.is_symlink():
        path.unlink()
    else:
        path.rmdir()  # remove the Windows junction only


def save(path, original, updated):
    if linklike(path) or (path.read_bytes() if path.exists() else None) != original:
        raise ValueError("规则在处理期间发生变化")
    if updated is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        dest = Path(output.name)
        output.write(updated)
    try:
        if original is None:
            os.link(dest, path)
        else:
            dest.chmod(stat.S_IMODE(path.stat().st_mode))
            os.replace(dest, path)
    finally:
        dest.unlink(missing_ok=True)


def configure(action, root, home, config):
    root = root.resolve()
    parent = home / ".agents"
    alias = parent / "skills"
    override = config / "AGENTS.override.md"
    if any(linklike(p) for p in (parent, config, override, config / "AGENTS.md")):
        raise ValueError("配置路径包含链接，请先人工检查")
    rules = override if override.is_file() and override.stat().st_size else config / "AGENTS.md"
    before = rules.read_bytes() if rules.exists() else None
    data = before or b""
    data.decode("utf-8-sig")
    if b"\0" in data:
        raise ValueError("全局规则需要 UTF-8 文本")
    linked = linklike(alias)
    if not linked and os.path.lexists(alias):
        raise ValueError("已有技能目录或文件，拒绝覆盖")
    target = root / "skills"
    current = alias.resolve() if linked else None
    if action != "uninstall":
        index = root / "INDEX.md"
        if (linklike(target) or not target.is_dir() or linklike(index)
                or not index.is_file() or not index.stat().st_size):
            raise ValueError("副本不完整，检查 skills 与 INDEX.md")
    if action == "status":
        if current != target or not alias.is_dir() or str(root / "INDEX.md").encode() not in data:
            raise ValueError("此副本未接入或索引路径不匹配")
        return "已接入 " + str(root)
    if linked:
        created = MARKER + b"1 -->" in data
        suffix = block(current.parent, created)
        if (current.name != "skills" or data.count(MARKER) != 1 or data.count(END) != 1
                or not data.endswith(suffix)):
            raise ValueError("非托管联接或规则已修改，拒绝接管。请用 status 检查")
        base = data[:-len(suffix)]
        if current != target and action != "switch":
            raise ValueError("另一个副本正在使用，仅 switch 可切换")
        if action in ("install", "switch") and current == target:
            return "已接入，无需修改"
    else:
        if MARKER in data or END in data:
            raise ValueError("发现残留规则，请检查联接")
        if action == "uninstall":
            return "没有托管联接"
        if action == "switch":
            raise ValueError("需先安装")
        base, created = data, before is None
    remove = action == "uninstall"
    after = (None if created and not base else base) if remove else base + block(root, created)
    parent.mkdir(exist_ok=True, parents=True)
    config.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=parent) as scratch:
        old = Path(scratch) / "old"
        if linked:
            alias.rename(old)
        added = False
        try:
            if not remove:
                bind(target, alias)
                added = True
                if not alias.samefile(target):
                    raise ValueError("新联接验证失败")
            save(rules, before, after)
        except BaseException:
            if added:
                detach(alias, target)
            if linked:
                old.rename(alias)
            raise
        if linked:
            detach(old, current)
    return "已解除接入，保留源码与运行环境" if remove else "已接入 " + str(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "install", "switch", "uninstall"], nargs="?", default="status")
    parser.add_argument("--home", type=Path, help="独立测试用户目录，同时隔离 .codex 和 .agents")
    parser.add_argument("--with-tools", action="store_true", help="另恢复 Windows x64 的 OCR 与 Agent Reach")
    args = parser.parse_args()
    home = args.home.resolve() if args.home else Path.home()
    config = home / ".codex" if args.home else Path(os.getenv("CODEX_HOME") or home / ".codex")
    if args.action in ("install", "switch"):
        if sys.version_info < (3, 11):
            parser.error("需要 Python 3.11+")
        try:
            import yaml  # noqa: F401
        except ImportError:
            parser.error("请先在当前 Python 安装 PyYAML，见 docs/setup.md")
        def run(script, *options):
            subprocess.run([sys.executable, "-B", "-X", "utf8", ROOT / "scripts" / script, *options], check=True)
        run("doctor.py", "--portable")
        if args.with_tools:
            if sys.platform != "win32":
                parser.error("附加工具仅支持 Windows x64")
            run("restore.py", "--apply")
            run("check-tools.py", "--runtime-only")
    elif args.with_tools:
        parser.error("--with-tools 仅用于 install 或 switch")
    print(configure(args.action, ROOT, home, config))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
