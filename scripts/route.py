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


def suggest(task, root=ROOT):
    rows = workflows(root)
    task = normalize(task)
    if re.search(r"(?:不要|不许|禁止|不得|不允许|无需|不用|避免)\s*(?:使用|访问|连接|请求|调用|进行)?"
                 r"(?:任何|外部|外部的)?(?:网络|外网|联网|在线检索|在线搜索)|"
                 r"(?:只|仅)(?:允许|使用|查看|检查|分析|审查|访问|读取)本地", task):
        task += " 禁止联网"
    eligible = [r for r in rows if not contains(task, r.get("exclude", []))]
    names = settings(root)
    explicit = dict.fromkeys(n for n in re.findall(r"\$([a-z0-9-]+)", task) if n in names)
    if explicit:
        selected = []
        for name in explicit:
            row = next((r for r in eligible if r["primary"] == name), None)
            if row:
                selected.append(row)
            elif not any(r["primary"] == name for r in rows):
                selected.append(dict(title="点名技能", primary=name, steps="核对入口和使用条件。"))
        return selected

    # Disambiguate the specific phrase, preserving other intents in the same request.
    text = re.sub(r"后台(?=服务|进程|任务|作业|守护程序)", "后端", task)
    text = re.sub(r"设计系统(?=架构|容量|边界|存储|数据库)", "系统设计 ", text)
    text = re.sub(r"(?<![a-z0-9])(?:rest(?:ful)?|graphql)[ -]*api(?![a-z0-9])", "api", text)
    if re.search(r"(?:设计|规划|改版|美化)[^,。;]{0,12}(?:后台|管理系统)(?!的?(?:架构|接口|api|数据库|后端|服务))", text):
        text += " 界面设计"
    if contains(text, ["ui"]) and contains(text, ["评审", "审查", "审核", "review"]):
        text += " 界面设计"
    # Only drop the clause about consuming an existing interface. Network and
    # project-wide limits above still apply to the entire request, even if named.
    clauses = re.split(r"[,。;.!?]|(?:另外|另行|同时|并且|以及|并|和)(?=设计|规划|评审)", text)
    backend_clauses = [c for c in clauses if not re.search(
        r"(?:调用|对接|使用)(?:现有|已有)(?:的)?(?:接口|api)", c)]
    backend = " ".join(backend_clauses)
    if any(re.search(r"(?:设计|规划|建模).{0,12}?(?:(?<![a-z0-9])api(?![a-z0-9])|接口|后端服务|后端任务|后端进程)"
                     r"|(?:评审|审查|审核)(?:一个)?后端服务(?!的?代码)", c) for c in backend_clauses):
        backend += " 接口设计"
    matches = []
    for row in eligible:
        candidate = backend if row["primary"] == "backend-architecture" else text
        if all(contains(candidate, group) for group in row["match"]):
            matches.append(row)
    names = {r["primary"] for r in matches}
    if "ui-ux-pro-max" in names and contains(text, ["审查", "评审", "审核", "review"]):
        # A frontend design critique need not involve a Git diff.
        if not contains(text, ["代码", "code", "git", "提交", "差异", "diff", "分支", "pr", "工作区", "重构"]):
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
    value = parser.parse_args().task
    matches = suggest(value if value is not None else sys.stdin.read(4096))
    if not matches:
        print("未命中预设流程，按索引和实际任务判断。")
    for row in matches:
        print(describe(row))


if __name__ == "__main__":
    main()
