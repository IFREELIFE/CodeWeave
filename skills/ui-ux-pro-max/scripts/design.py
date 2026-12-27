"""Offline design lookup. Pass only explicitly supported, read-only options."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from releases import policies, vendor_check


def normalize(query):
    # A bare "admin dashboard" often matches an IoT control panel.
    query = re.sub(r"(?i)\banalytics dashboard\b", "analytics dashboard kpi metric", query)
    for label, hint in (("个人主页", "personal portfolio projects"),
                        ("库存管理", "inventory stock warehouse"),
                        ("数据看板", "分析仪表盘")):
        if label in query:
            query += " " + hint
    # Don't turn a request to avoid dark mode into a dark preference.
    if re.search(r"(?:不|无需|避免|取消|关闭|禁用|去掉|不要|不需要)[^，。]{0,6}(?:深色|暗色|黑暗)模式", query):
        return query + " light mode"
    if "浅色模式" in query:
        return query + " light mode"
    if any(term in query for term in ("深色模式", "暗色模式", "黑暗模式")):
        return query + " dark mode"
    return query


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if sys.argv[1:2] == ["--contrast"]:
        parser.add_argument("--contrast", required=True, nargs=2, metavar=("INK", "SURFACE"))
        colors = parser.parse_args().contrast
        if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
            parser.error("请输入两个 #RRGGBB 纯色")
        policies(ROOT)
        vendor_check(ROOT)
        sys.path.insert(0, str(ROOT / "vendor/ui-ux-pro-max/scripts"))
        from design_system import _contrast_ratio
        ratio = _contrast_ratio(*colors)
        print(json.dumps({"ratio": ratio, "at_least_3": ratio >= 3, "at_least_4_5": ratio >= 4.5}))
        return 0
    parser.add_argument("query")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--design-system", action="store_true")
    mode.add_argument("--domain", "-d")
    mode.add_argument("--stack", "-s")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--max-results", "-n", type=int, choices=range(1, 21))
    parser.add_argument("--format", choices=["ascii", "markdown"])
    parser.add_argument("--tokens", choices=["css", "dtcg"])
    parser.add_argument("--rtl", choices=["all", "full", "partial", "caveats"])
    parser.add_argument("--lang")
    parser.add_argument("--direction", choices=["ltr", "rtl"])
    parser.add_argument("--ui-direction", choices=["ltr", "rtl"])
    for option in ("density", "variance", "motion"):
        parser.add_argument("--" + option, type=int, choices=range(1, 11))
    args = vars(parser.parse_args())
    query = args.pop("query").strip()
    if not query or query.startswith("-"):
        parser.error("请提供简短的产品或界面描述")
    if args["design_system"] or args["domain"] == "product":
        query = normalize(query)
    if args["design_system"] and not args["lang"] and "简体中文" in query:
        args["lang"] = "zh-Hans"
    # No raw pass-through. Bind values with '=' so a value cannot become another option.
    options = []
    for key, value in args.items():
        if value is not None and value is not False:
            flag = "--" + key.replace("_", "-")
            options.append(flag if value is True else f"{flag}={value}")
    policies(ROOT)
    vendor_check(ROOT)
    entry = ROOT / "vendor/ui-ux-pro-max/scripts/search.py"
    return subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8",
                           entry, query, *options], timeout=30).returncode


if __name__ == "__main__":
    sys.exit(main())
