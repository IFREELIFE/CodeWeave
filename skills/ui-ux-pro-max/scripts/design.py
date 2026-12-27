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
# Explicit screens outrank the product context (e.g. a login page for an admin app).
PAGE_RULES = {
    "landing": r"(?:营销|产品)?(?:落地页|宣传页|营销页|推广页|介绍页|产品官网)|\blanding(?: page)?\b",
    "reset": r"密码重置|重置密码|忘记密码|找回密码|\b(?:password reset|reset password|forgot password)\b",
    "register": r"注册(?:页|界面|表单|流程)|\b(?:sign[ -]?up|registration|register)\b",
    "login": r"登[录陆](?:页|界面|表单|流程|框)|\b(?:sign[ -]?in|login)\b",
    "settings": r"设置页|设置界面|系统设置|偏好设置|配置页|\bsettings\b",
    "form": r"表单|编辑页|新建页|新增页|创建页|\b(?:form|(?:edit|create) (?:page|record|screen))\b",
    "detail": r"详情(?:页|界面)?|明细页|\bdetails?\b",
    "list": r"列表页?|数据表格|清单页|\b(?:list|table)\b",
    "dashboard": r"仪表盘|数据看板|数据概览|\bdashboard\b",
}
NOT_PAGE = re.compile(r"(?:不要|不需要|不允许|不做|避免|不是|无需|拒绝|禁止|别|不含|排除|"
                      r"\b(?:no|not|without|avoid))\s*(?:做成|使用|采用|设计|生成|包含|做|a |the )?\s*$", re.I)


def page_request(query, override):
    selected = None
    for page, pattern in PAGE_RULES.items():
        def evaluate(match):
            nonlocal selected
            if NOT_PAGE.search(match.string[:match.start()]):
                return " "
            selected = selected or page
            return match[0]
        query = re.sub(pattern, evaluate, query, flags=re.I)
    return query, override or selected


def normalize(query, page_type=None):
    """Keep workflow intent separate from product keywords used by the search index."""
    query, page = page_request(query, page_type)
    admin = bool(ADMIN.search(query))
    if not page and admin:
        page = "list"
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
    if page == "landing":
        query += " landing page"
    elif page or admin or dashboard:
        query += " internal tool"
    return query, page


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
    parser.add_argument("--page-type", choices=tuple(PAGE_RULES), help="Target screen for --design-system")
    parser.add_argument("--allow-theme", choices=["light", "dark"], action="append", help="Additional switchable theme")
    parser.add_argument("--exclude-theme", choices=["light", "dark"], action="append", help="Forbidden theme")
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
        query, page = normalize(query, args["page_type"])
    if args["design_system"] and not args["lang"] and "简体中文" in query:
        args["lang"] = "zh-Hans"
    design_options = ("style", "theme", "page_type", "allow_theme", "exclude_theme")
    if not args["design_system"] and any(args[k] is not None for k in design_options):
        parser.error("页面、主题与风格参数仅适用于 --design-system")
    policies(ROOT)
    vendor_check(ROOT)
    if args["design_system"]:
        if args["rtl"]:
            parser.error("--rtl requires a style or product search")
        if args["full"] or args["max_results"]:
            print("忽略仅用于检索的 --full 或 --max-results", file=sys.stderr)
        payload = json.dumps(dict(args, query=query, original=original, page_type=page)).encode("utf8")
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
