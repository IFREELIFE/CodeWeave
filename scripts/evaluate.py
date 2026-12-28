"""Score a fixed suite of local routing decisions. Does not execute any skill."""
import argparse
import json
import sys

import yaml

from releases import ROOT, settings
from route import select, workflows


def evaluate(root=ROOT):
    names = settings(root)
    rows = workflows(root, config=names)
    scenarios = yaml.safe_load((root / "tests/scenarios.yaml").read_text(encoding="utf8"))
    combinations = yaml.safe_load((root / "tests/combinations.yaml").read_text(encoding="utf8"))
    combinations.extend(json.loads((root / "tests/v6/route.json").read_text(encoding="utf8")))
    if set(scenarios) != set(names) or not combinations:
        raise ValueError("场景清单缺失或过期")
    failures, counts = [], dict(include=0, exclude=0, explicit=0, combined=0)

    def check(group, ok, expected, actual):
        counts[group] += 1
        if not ok:
            failures.append(dict(group=group, case=counts[group], expected=expected, actual=actual))

    def match(task, **kwargs):
        return [row["primary"] for row in select(task, rows, names, **kwargs)]

    for name, cases in scenarios.items():
        for group in ("include", "exclude"):
            samples = cases[group]
            if (not isinstance(samples, list) or len(set(samples)) < 2
                    or not all(isinstance(x, str) and x.strip() for x in samples)):
                raise ValueError(f"场景不足 {name} {group}")
            for task in samples:
                actual = match(task)
                check(group, (name in actual) == (group == "include"), name, actual)
        actual = match("$" + name)
        check("explicit", actual == [name], [name], actual)

    for row in combinations:
        expected = row["expect"]
        actual = match(row["task"], stack=row.get("stack", ()), offline=row.get("offline", False))
        check("combined", actual == expected, expected, actual)
    return dict(skills=len(names), counts=counts, passed=sum(counts.values()) - len(failures),
                total=sum(counts.values()), failures=failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = evaluate()
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"{report['skills']} 个技能，候选检查通过 {report['passed']}/{report['total']}")
        for failure in report["failures"]:
            print(failure)
    sys.exit(int(bool(report["failures"])))
