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
    if re.search(r"订单后台|订单管理后台|订单管理系统", query):
        query += " ecommerce retail store internal tool"
    elif "分析仪表盘" in query or "analytics dashboard" in query.lower():
        query += " internal tool"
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
    parser.add_argument("--theme", choices=["dark", "light"], help="Target mode for --design-system")
    parser.add_argument("--style", help="Style ID or exact name for --design-system")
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
    original = query
    if args["design_system"] or args["domain"] == "product":
        query = normalize(query)
    if args["design_system"] and not args["lang"] and "简体中文" in query:
        args["lang"] = "zh-Hans"
    if not args["design_system"] and (args["style"] is not None or args["theme"] is not None):
        parser.error("--style and --theme require --design-system")
    policies(ROOT)
    vendor_check(ROOT)
    if args["design_system"]:
        if args["rtl"]:
            parser.error("--rtl requires a style or product search")
        if args["full"] or args["max_results"]:
            print("忽略仅用于检索的 --full 或 --max-results", file=sys.stderr)
        payload = json.dumps(dict(args, query=query, original=original)).encode("utf8")
        renderer = Path(__file__).resolve().with_name("render.py")
        return subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", renderer],
                              input=payload, timeout=30).returncode
    # No raw pass-through. Bind values with '=' so a value cannot become another option.
    options = []
    for key, value in args.items():
        if value is not None and value is not False:
            flag = "--" + key.replace("_", "-")
            options.append(flag if value is True else f"{flag}={value}")
    entry = ROOT / "vendor/ui-ux-pro-max/scripts/search.py"
    return subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8",
                           entry, query, *options], timeout=30).returncode


if __name__ == "__main__":
    sys.exit(main())
