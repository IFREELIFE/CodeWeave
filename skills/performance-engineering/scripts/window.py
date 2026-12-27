"""Summarize one completed window of sanitized operations. Does not send traffic."""
import argparse
import json
import math
import sys


def unique(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("重复字段")
    return row


def summarize(rows, seconds):
    if type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("窗口秒数必须是有限正数")
    if not isinstance(rows, list):
        raise ValueError("需要数组")
    latencies = []
    for row in rows:
        if (not isinstance(row, dict) or row.keys() != {"ok", "ms"}
                or type(row["ok"]) is not bool or type(row["ms"]) not in (float, int)
                or not math.isfinite(row["ms"]) or row["ms"] < 0):
            raise ValueError("仅接受布尔 ok 和非负有限数值 ms")
        if row["ok"]:
            latencies.append(row["ms"])
    latencies.sort()
    n = len(rows)
    failed = n - len(latencies)
    percentiles = {f"p{q}": latencies[(q * len(latencies) + 99) // 100 - 1] if latencies else None
                   for q in (50, 95, 99)}
    return dict(count=n, failures=failed, error_fraction=failed / n if n else None,
                completed_per_second=n / seconds, success_ms=percentiles)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, required=True)
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(8_388_609)
        if len(raw) > 8_388_608:
            parser.error("窗口文件超过 8 MiB")
        print(json.dumps(summarize(json.loads(raw, object_pairs_hook=unique), args.seconds), allow_nan=False))
    except (ValueError, ArithmeticError, RecursionError):
        parser.error("检查窗口秒数和输入格式，仅接受包含 ok 与 ms 的 JSON 对象数组")
