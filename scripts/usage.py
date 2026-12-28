"""Optional local aggregate counters. Accept only known skills and fixed outcomes."""
import argparse
from contextlib import closing
import sqlite3

from releases import ROOT, policies, settings

OUTCOMES = ("success", "dependency", "permission", "network", "incomplete", "other")


def enabled(root=ROOT):
    return policies(root)["maintenance"]["statistics"]


def counters(root=ROOT, record=None):
    if not enabled(root):
        return None
    # Windows runner profiles can use short names for an ancestor of TEMP.
    # Canonicalize the trusted checkout, then reject redirection inside it.
    path = root.resolve(strict=True) / ".runtime/usage.sqlite3"
    if path.resolve() != path:
        raise ValueError("统计路径不允许重定向")
    if record is None:
        if not path.exists():
            return []
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute("SELECT skill, outcome, n FROM counts ORDER BY skill, outcome").fetchall()
    skill, outcome = record
    if skill not in settings(root) or outcome not in OUTCOMES:
        raise ValueError("仅接受清单中的技能名和固定结果类别")
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path, timeout=3)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS counts (skill TEXT, outcome TEXT, n INTEGER,"
                   " PRIMARY KEY (skill, outcome)) WITHOUT ROWID")
        db.execute("INSERT INTO counts VALUES (?, ?, 1) ON CONFLICT(skill, outcome)"
                   " DO UPDATE SET n = n + 1", (skill, outcome))
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--record", nargs=2, metavar=("SKILL", "OUTCOME"), help=", ".join(OUTCOMES))
    action.add_argument("--show", action="store_true", help="只读汇总")
    args = parser.parse_args()
    try:
        rows = counters(record=args.record)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(1, f"统计未完成，已跳过。{type(exc).__name__}\n")
    if rows is None:
        print("统计已关闭")
    elif args.record:
        print("计数已更新")
    elif not rows:
        print("暂无记录")
    else:
        for skill, outcome, count in rows:
            print(skill, outcome, count)


if __name__ == "__main__":
    main()
