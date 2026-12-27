"""Preview skill suggestions locally. Never run skills or log the input."""
import argparse
import re
import sys
import unicodedata

import yaml

from releases import ROOT, settings


def workflows(root=ROOT):
    rows = yaml.safe_load((root / "config/workflows.yaml").read_text(encoding="utf8"))
    names = set(settings(root))
    titles = set()
    if not isinstance(rows, list) or not rows:
        raise ValueError("协作流程为空")
    for row in rows:
        title, primary, groups = row["title"], row["primary"], row["match"]
        follow = row.get("follow", {})
        if (not title or title in titles or primary not in names or primary in follow
                or not set(follow) <= names):
            raise ValueError(f"流程重名或技能引用有误 {title}")
        titles.add(title)
        if not isinstance(groups, list) or not groups:
            raise ValueError(f"缺少匹配条件 {title}")
        for words in [*groups, row.get("exclude", [])]:
            if not isinstance(words, list) or any(not isinstance(w, str) or not w.strip() for w in words):
                raise ValueError(f"匹配词有误 {title}")
        if any(not g for g in groups) or not all(isinstance(v, str) and v.strip()
                                                for v in [title, row["steps"], *follow.values()]):
            raise ValueError(f"条件或说明为空 {title}")
    return rows


def normalize(text):
    text = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    # Spaces at script boundaries are optional, but keep English words separate.
    return re.sub(r"(?<=[一-鿿]) (?=[a-z0-9])|(?<=[a-z0-9]) (?=[一-鿿])", "", text)


def contains(text, words):
    for word in words:
        key = normalize(word)
        left = r"(?<![a-z0-9])" if key[0].isascii() and key[0].isalnum() else ""
        right = r"(?![a-z0-9])" if key[-1].isascii() and key[-1].isalnum() else ""
        if re.search(left + re.escape(key) + right, text):
            return True
    return False


# A limit covers all clauses, including an explicitly named network skill.
LOCAL_ONLY = re.compile(
    r"保密|机密|非公开|内部资料|内部仓库|私有|私人|内网|离线|"
    r"(?:不(?:得|许|要|准|能|可|需要|允许|用)?|严禁|禁止|别|无需|避免)\s*"
    r"(?:使用|访问|连接|请求|调用|进行|向)?(?:任何|外部的?)?(?:网络|外网|联网|外联|上网|在线检索|在线搜索)|"
    r"(?:只|仅)(?:允许|使用|用|看|查看|检查|分析|审查|访问|读取|限|在)?本地|"
    r"(?<![a-z])(?:private|confidential|internal[ -]only|non[ -]public|do not (?:access|use) (?:the )?(?:internet|network)|"
    r"no (?:internet|network|web)|offline|local[ -]only)(?![a-z])")
BACKEND_OBJECT = re.compile(
    r"架构|接口|(?<![a-z0-9])api(?![a-z0-9])|后端|数据库|服务拆分|服务端|事务|幂等|存储选型")
VISUAL_OBJECT = re.compile(
    r"界面|页面|设计稿|视觉|配色|色彩|布局|主题|[深浅暗]色模式|登录页|注册页|详情页|列表页|表单|改版|"
    r"仪表盘|看板|设计系统|全栈|(?<![a-z0-9])ui(?![a-z0-9])")
CONSUME = re.compile(r"(?:调用|对接|使用)(?:现有|已有)的?(?:接口|api)(?:契约)?")
REVIEW = ["审查", "评审", "审核", "review"]


def design_intents(text):
    """Separate the product being discussed from the requested deliverables."""
    backend, visual = [], []
    for clause in re.split(r"[,。;.!?\n]|(?:另外|另行|同时|并且|以及|并|和)(?=设计|规划|评审)", text):
        # Remove only the consumption phrase, retaining new design work around it.
        target = CONSUME.sub(" ", clause)
        if re.search(r"(?:设计|规划|建模).{0,18}?(?:(?<![a-z0-9])api(?![a-z0-9])|接口|后端服务|后端任务|后端进程|数据库)"
                     r"|(?:评审|审查|审核)(?:一个)?后端服务(?!的?代码)", target):
            target += " 接口设计"
        backend.append(target)
        # A reference to an admin product alone does not request a UI design.
        combined = re.search(r"(?:管理后台|管理系统|后台)(?:与|和|及|以及|、)(?:后端|接口|api|数据库)", clause)
        if BACKEND_OBJECT.search(target) and not (VISUAL_OBJECT.search(clause) or combined):
            continue
        if re.search(r"(?:设计|规划|改版|美化).{0,12}(?:后台|管理系统)", clause):
            clause += " 界面设计"
        visual.append(clause)
    return " ".join(backend), " ".join(visual)


def suggest(task, root=ROOT, *, offline=False):
    rows = workflows(root)
    names = settings(root)
    # Preserve line breaks as clause separators before folding whitespace.
    task = normalize(";".join(task.splitlines()))
    offline = offline or bool(LOCAL_ONLY.search(task))
    eligible = [r for r in rows if not contains(task, r.get("exclude", []))
                and not (offline and names[r["primary"]].get("network") == "public")]
    explicit = dict.fromkeys(n for n in re.findall(r"\$([a-z0-9-]+)", task) if n in names)
    if explicit:
        selected = []
        for name in explicit:
            row = next((r for r in eligible if r["primary"] == name), None)
            if row:
                selected.append(row)
            elif not any(r["primary"] == name for r in rows) and not (offline and names[name].get("network") == "public"):
                selected.append(dict(title="点名技能", primary=name, steps="核对入口和使用条件。"))
        return selected

    text = re.sub(r"后台(?=服务|进程|任务|作业|守护程序)", "后端", task)
    text = re.sub(r"设计系统(?=架构|容量|边界|存储|数据库)", "系统设计 ", text)
    text = re.sub(r"(?<![a-z0-9])(?:rest(?:ful)?|graphql)[ -]*api(?![a-z0-9])", "api", text)
    backend, visual = design_intents(text)
    if contains(visual, ["ui"]) and contains(text, REVIEW):
        visual += " 界面设计"
    review = re.sub(r"(?:不要|不做|无需|不用|不)(?:审查|评审|审核)(?:前端|后端)?代码", "", text)
    candidates = {"backend-architecture": backend, "ui-ux-pro-max": visual, "open-code-review-delegate": review}
    matches = []
    for row in eligible:
        candidate = candidates.get(row["primary"], text)
        if all(contains(candidate, group) for group in row["match"]):
            matches.append(row)
    if any(r["primary"] == "ui-ux-pro-max" for r in matches) and contains(text, REVIEW):
        # A frontend design critique need not involve a Git diff.
        if not contains(review, ["代码", "code", "git", "提交", "差异", "diff", "分支", "pr", "工作区", "重构"]):
            matches = [r for r in matches if r["primary"] != "open-code-review-delegate"]
            if not contains(text, ["实现", "开发", "兼容", "无障碍", "键盘", "html", "css"]):
                matches = [r for r in matches if r["primary"] != "modern-web-guidance"]
    return matches


def describe(row):
    text = f"{row['title']} → {row['primary']}。{row['steps']}"
    for name, when in row.get("follow", {}).items():
        text += f" 配合 {name}（{when.rstrip('。')}）。"
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", help="仅输入脱敏短语，也可通过标准输入提供")
    parser.add_argument("--offline", action="store_true", help="禁止公开检索候选，包括点名技能")
    args = parser.parse_args()
    matches = suggest(args.task if args.task is not None else sys.stdin.read(), offline=args.offline)
    if not matches:
        print("未命中预设流程，按索引和实际任务判断。")
    for row in matches:
        print(describe(row))


if __name__ == "__main__":
    main()
