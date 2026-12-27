"""Compare case IDs and typed JSON observations locally, without echoing values."""
import argparse
from decimal import Decimal
import json
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("重复字段")
        result[key] = value
    return result


def reject(value):
    raise ValueError("不支持非有限数值")


def cases(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(4_194_305)
    if len(raw) > 4_194_304:
        raise ValueError("请分批，每份最多 4 MiB")
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_constant=reject,
                      parse_float=Decimal, parse_int=Decimal)
    if not isinstance(data, dict) or not data or any(not k.strip() for k in data):
        raise ValueError("需要非空场景字典")
    return data


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def compare(expected, actual):
    return dict(missing=sorted(expected.keys() - actual.keys()),
                extra=sorted(actual.keys() - expected.keys()),
                changed=sorted(k for k in expected.keys() & actual.keys() if not same(expected[k], actual[k])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected")
    parser.add_argument("actual")
    args = parser.parse_args()
    try:
        report = compare(cases(args.expected), cases(args.actual))
    except (OSError, ValueError, ArithmeticError, RecursionError):
        parser.error("无法读取有效场景，请检查大小、编号、重复字段和 JSON 格式")
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(int(any(report.values())))
