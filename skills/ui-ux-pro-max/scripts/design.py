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


ADMIN = re.compile(r"管理后台|后台管理|管理系统|管理界面|后台界面|后台页面|"
                   r"(?:订单|库存|用户|权限|运营|财务|数据|业务|电商)后台(?!服务|进程|任务|作业)|"
                   r"后台(?=$|[\s，。,.、;；]|的?(?:首页|主页|面板|设计|改版|主题|深色|浅色|暗色|配色|布局|系统))|"
                   r"\badmin (?:dashboard|panel|console|portal)\b", re.I)
PAGE = r"(?:落地页|宣传页|营销页|推广页|产品官网|\blanding(?: page)?\b)"


def normalize(query):
    """Keep workflow intent separate from product keywords used by the search index."""
    admin = bool(ADMIN.search(query))
    query = re.sub(rf"(?:不要|避免|不是|无需|不做|拒绝)(?:做成|使用|采用)?\s*{PAGE}", " ", query, flags=re.I)
    landing = bool(re.search(PAGE, query, re.I))
    dashboard = bool(re.search(r"分析仪表盘|数据看板|analytics dashboard", query, re.I))
    query = re.sub(r"(?i)\banalytics dashboard\b", "analytics dashboard kpi metric", query)
    if "个人主页" in query:
        query += " personal portfolio projects"
    if "数据看板" in query:
        query += " 分析仪表盘"
    if re.search(r"订单后台|订单管理后台|订单管理系统", query):
        query += " ecommerce retail store"
    elif "库存管理" in query or "库存后台" in query:
        query += " inventory stock warehouse"
    elif admin and re.search(r"物联网|智能家居|\biot\b|smart home", query, re.I):
        query += " smart home iot"
    elif admin and not dashboard:
        query += " saas b2b software"
    if admin:
        # The upstream aliases for these expressions include IoT search terms.
        query = ADMIN.sub(" ", query)
    if landing:
        query += " landing page"
    elif admin or dashboard:
        query += " internal tool"
    return query, (admin or dashboard) and not landing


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
        query, internal = normalize(query)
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
        payload = json.dumps(dict(args, query=query, original=original, internal=internal)).encode("utf8")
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
