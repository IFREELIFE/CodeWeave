"""Unified checks for the personal library; only --discovery starts a Codex CLI."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

import yaml
from index import ROOT, catalog
from route import workflows
import releases


def command(*args, cwd=ROOT, timeout=60):
    result = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: " +
                           result.stderr.decode("utf8", "replace")[-350:])
    return result.stdout.decode("utf8", "replace")


def manifest(root):
    cfg = yaml.safe_load((root / "config/manifest.yaml").read_text(encoding="utf8"))["skills"]
    dirs = {p.name for p in (root / "skills").iterdir() if p.is_dir() and not p.name.startswith(".")}
    if not cfg or set(cfg) != dirs:
        raise ValueError(f"清单与技能目录不一致 {set(cfg) ^ dirs}")
    for name, item in cfg.items():
        if not item.get("category") or (item.get("source") and not item.get("version")):
            raise ValueError(f"{name} 缺少分类或来源版本")
        for rel in item.get("resources", []):
            path = (root / rel).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
                raise ValueError(f"{name} 资源缺失或越界 {rel}")
    return cfg


def markdown(root):
    entries = list((root / "skills").rglob("SKILL.md"))
    for entry in entries:
        if entry.parent.parent != root / "skills":
            raise ValueError(f"发现未索引的嵌套技能 {entry}")
        text = entry.read_text(encoding="utf8")
        if text.count(chr(96) * 3) % 2 or re.search(r"^\[TODO:", text, re.M):
            raise ValueError(f"检查未闭合代码块或未完成标记 {entry}")
        for link in re.findall(r"\]\(([^)\n]+)\)", text):
            if link.startswith(("https://", "http://", "#")):
                continue
            dest = (entry.resolve().parent / link.split("#")[0]).resolve()
            if not dest.is_relative_to(root.resolve()) or not dest.exists():
                raise ValueError(f"失效资源链接 {entry} -> {link}")
    return len(entries)


def review_files(root):
    files = [*root.glob("*.md"), root / "vendor/TOOLS.md", root / "VERSION",
             root / ".gitattributes", root / ".gitignore"]
    for folder in ("skills", "scripts", "config", "templates", "tests", ".github", "docs"):
        files.extend((root / folder).rglob("*"))
    return sorted(f.relative_to(root).as_posix() for f in files
                  if f.is_file() and (f.name in ("VERSION", ".gitattributes", ".gitignore") or
                                      f.suffix in {".md", ".py", ".mjs", ".yaml", ".yml", ".ps1", ".sha256", ".ts",
                                                   ".vue", ".rs", ".kt", ".java", ".toml", ".json", ".lock",
                                                   ".kts", ".html", ".css", ".sh", ".properties", ".xml", ".sql", ".txt"}))


def check_index(portable=False):
    expected = catalog(ROOT)
    if expected != (ROOT / "INDEX.md").read_text(encoding="utf8"):
        raise ValueError("索引过期，请运行 scripts/index.py")
    count = markdown(ROOT)
    if portable:
        return f"{count} 个入口（仅库内校验）"
    validator = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") / "skills/.system/skill-creator/scripts/quick_validate.py"
    if validator.is_file():
        for entry in sorted((ROOT / "skills").glob("*/SKILL.md")):
            command(sys.executable, "-B", "-X", "utf8", validator, entry.parent)
    else:
        print("WARN 未找到 Codex 附加校验器，仅执行本库校验")
    return f"{count} 个入口"


def host():
    alias = Path.home() / ".agents/skills"
    if not alias.is_dir() or not alias.samefile(ROOT / "skills"):
        raise ValueError(f"目录联接不匹配 {alias}")
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    override = home / "AGENTS.override.md"
    rules = override if override.exists() and override.stat().st_size else home / "AGENTS.md"
    if str(ROOT / "INDEX.md") not in rules.read_text(encoding="utf8"):
        raise ValueError(f"全局规则缺少当前索引路径 {rules}")


def discovery():
    with tempfile.TemporaryDirectory() as tmp:
        context = command("codex", "debug", "prompt-input", cwd=tmp, timeout=90)
    for name in manifest(ROOT):
        if context.count("- " + name + ":") != 1:
            raise ValueError(f"跨项目未发现或重复 {name}")
    if "每项任务先查个人技能库" not in context:
        raise ValueError("跨项目未加载全局偏好")


def web_check():
    # Don't execute a vendor bundle if even one of its pinned files has drifted.
    releases.vendor_check()
    cli = ROOT / "skills/modern-web-guidance/scripts/mwg.mjs"
    pkg = ROOT / "vendor/modern-web-guidance/skills/modern-web-guidance"
    if int(command("node", "-p", "process.versions.node.split('.')[0]")) < 22:
        raise ValueError("需要 Node.js 22+")
    if command("node", cli, "--version").strip() != manifest(ROOT)["modern-web-guidance"]["version"]:
        raise ValueError("Web 工具版本不匹配")
    guides = {p.stem for p in (pkg / "guides").rglob("*.md") if p.stat().st_size}
    ids = {g["id"] for g in json.loads(command("node", cli, "list"))}
    if not ids or ids - guides:
        raise ValueError(f"指南缺失 {ids - guides}")
    if not any(r["id"] == "dialog" for r in json.loads(command("node", cli, "search", "confirmation modal dialog"))):
        raise ValueError("检索未命中 dialog")
    return f"{len(ids)} 条指南"


def architecture_check(root=ROOT):
    files = set()
    for name in ("architecture-designer", "api-designer"):
        folder = root / "vendor/jeffallan" / name
        content = (folder / "SKILL.md").read_text(encoding="utf8")
        refs = set(re.findall(r"`(references/[a-z-]+\.md)`", content))
        if not refs or refs != {p.relative_to(folder).as_posix() for p in (folder / "references").glob("*.md")}:
            raise ValueError(f"{name} 引用和实际资料不匹配")
        for ref in refs:
            path = folder / ref
            if not path.read_text(encoding="utf8").strip():
                raise ValueError(f"空白参考文档 {path}")
            files.add(path)
    return f"{len(files)} 份参考资料"


def check_prompt(root, name):
    interface = f"skills/{name}/agents/openai.yaml"
    prompt = yaml.safe_load((root / interface).read_text(encoding="utf8"))["interface"]["default_prompt"]
    if not re.search(r"\$" + re.escape(name) + r"(?![a-z0-9-])", prompt):
        raise ValueError(f"默认提示未引用本技能 {name}")
    return interface


def reference_check(root=ROOT):
    """Check the selected Markdown modules against both the entries and manifest."""
    cfg = releases.settings(root)
    total = 0
    for name, modules in releases.REFERENCE_MODULES.items():
        entry = root / "skills" / name / "SKILL.md"
        links = re.findall(r"\]\(\.\./\.\./(vendor/jeffallan/[^)\n]+)\)", entry.read_text(encoding="utf8"))
        selected = set()
        for module in modules:
            base = root / "vendor/jeffallan" / module
            docs = [p for p in base.rglob("*") if p.is_file()]
            if not docs:
                raise ValueError(f"缺少参考模块 {module}")
            for path in docs:
                if path.parent != base / "references" or path.suffix != ".md":
                    raise ValueError(f"参考模块包含额外文件 {path}")
                body = path.read_text(encoding="utf8")
                if not body.startswith("# ") or "\n## " not in body or body.count(chr(96) * 3) % 2:
                    raise ValueError(f"参考资料章节或代码块不完整 {path}")
                selected.add(path.relative_to(root).as_posix())
        interface = check_prompt(root, name)
        expected = selected | {interface, "vendor/jeffallan/LICENSE"}
        if set(links) != selected or set(cfg[name]["resources"]) != expected:
            raise ValueError(f"入口、清单和参考资料不一致 {name}")
        total += len(selected)
    return f"{total} 份参考资料"


def project_check(root=ROOT):
    root = root.resolve()
    cfg = releases.settings(root)
    modules = {"project-creation": ["project-scaffolding"],
               "project-intelligence": ["awesome-copilot"],
               "project-planning": ["spec-kit", "jeffallan/feature-forge"]}
    count = 0
    for name, folders in modules.items():
        entry = root / "skills" / name / "SKILL.md"
        links = {(entry.parent / rel).resolve().relative_to(root).as_posix()
                 for rel in re.findall(r"\]\(([^)\n]+)\)", entry.read_text(encoding="utf8"))}
        licenses = {"vendor/" + folder.split("/")[0] + "/LICENSE" for folder in folders}
        if links | licenses | {check_prompt(root, name)} != set(cfg[name]["resources"]):
            raise ValueError(f"项目入口与资源清单不一致 {name}")
        docs = set()
        for folder in folders:
            base = root / "vendor" / folder
            selected = {p.relative_to(root).as_posix() for p in base.rglob("*") if p.is_file()} - licenses
            if not selected:
                raise ValueError(f"缺少项目参考资料 {folder}")
            for rel in selected:
                path = root / rel
                body = path.read_text(encoding="utf8")
                if path.suffix != ".md" or not body.startswith("# ") or "\n## " not in body or body.count(chr(96) * 3) % 2:
                    raise ValueError(f"项目参考资料格式错误 {rel}")
            docs.update(selected)
        if docs != {link for link in links if link.startswith("vendor/")}:
            raise ValueError(f"项目入口与参考资料不一致 {name}")
        count += len(docs)
    return f"{count} 份参考资料"


def practice_check(root=ROOT):
    """Verify locally authored skills without executing their project commands."""
    cfg = releases.settings(root)
    policy = releases.policies(root)
    entries = {k for k, row in cfg.items() if row.get("origin") == "personal"}
    if not entries or entries != {k for k, v in policy.items() if v.get("mode") == "local_guidance"}:
        raise ValueError("本地工程技能与策略不一致")
    routes = [row["primary"] for row in workflows(root)]
    for name in sorted(entries):
        base = root / "skills" / name
        interface = check_prompt(root, name)
        docs = (base / "SKILL.md").read_text(encoding="utf8")
        links = {(base / rel).resolve().relative_to(root.resolve()).as_posix()
                 for rel in re.findall(r"\]\(([^)\n]+)\)", docs)}
        actual = {p.relative_to(root).as_posix() for p in base.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p != base / "SKILL.md"}
        if (routes.count(name) != 1 or cfg[name]["network"] != "offline"
                or policy[name] != {"mode": "local_guidance"} or actual != links | {interface}
                or actual != set(cfg[name]["resources"])):
            raise ValueError(f"检查本地工程技能的路由、权限和资源 {name}")
    return entries


def design_check():
    app = ROOT / "skills/ui-ux-pro-max/scripts/design.py"
    with tempfile.TemporaryDirectory() as tmp:
        result = json.loads(command(sys.executable, "-I", "-B", "-X", "utf8", app,
                                    "分析仪表盘 深色模式", "--design-system", "--lang", "zh-Hans",
                                    "--json", cwd=tmp))
        design = result["design_system"]
        if (design["category"] != "Analytics Dashboard" or design["color_mode"] != "dark"
                or design["page_type"] != "dashboard" or "Trend charts" not in design["pattern"]["sections"]
                or design["theme_policy"]["default"] != "dark"
                or result["persistence"] is not None or any(Path(tmp).iterdir())):
            raise ValueError("UI 离线设计结果或写入行为异常")
    return design["typography"]["body"]


def evaluation_check(root=ROOT):
    from evaluate import evaluate
    result = evaluate(root)
    if result["failures"]:
        raise ValueError(f"候选不符合预期 {result['failures'][:2]}")
    return f"{result['passed']}/{result['total']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discovery", action="store_true")
    parser.add_argument("--review", action="store_true", help="另列出人工审查范围")
    parser.add_argument("--portable", action="store_true", help="只查仓库，独立于个人配置、Codex 和可选工具")
    args = parser.parse_args()
    if args.portable and args.discovery:
        parser.error("--portable 与 --discovery 不能同时使用")
    checks = [("清单与资源", lambda: len(manifest(ROOT))), ("索引、格式与链接", lambda: check_index(args.portable)),
              ("协作流程", lambda: len(workflows())),
              ("固定上游资源", releases.vendor_check),
              ("依赖版本", lambda: releases.dependencies(portable=args.portable)), ("权限约束", lambda: bool(releases.policies())),
              ("Web 离线检索", web_check),
              ("UI 离线设计", design_check), ("后端架构与接口", architecture_check),
              ("调试、测试与数据库", reference_check),
              ("项目识别、创建与规划", project_check),
              ("本地工程技能", lambda: len(practice_check())),
              ("技能候选评估", evaluation_check)]
    if args.portable:
        print("PORTABLE 不验证全局接入、Codex、OCR 和 Agent Reach 的运行环境")
    else:
        checks.extend([("全局接入", host),
                       ("委托审查与公开检索", lambda: runpy.run_path(str(ROOT / "scripts/check-tools.py"))["check_tools"]())])
    if args.discovery:
        checks.append(("库外 Codex 发现", discovery))
    if args.review:
        from review_coverage import report, summary
        inventory = review_files(ROOT)
        print("维护清单", len(inventory), "项，另核验固定上游资源")
        for path in inventory:
            print("REVIEW", path)
        if (ROOT / ".git").exists():
            checks.append(("工作区审查范围", lambda: summary(report())))
        else:
            print("WARN 独立副本缺少 Git 元数据，跳过工作区覆盖统计")
    errors = 0
    for label, fn in checks:
        try:
            result = fn()
            print("PASS", label, result if result is not None else "", flush=True)
        except Exception as exc:
            errors += 1
            print("FAIL", label, str(exc)[:450], flush=True)
    print("MySkills", (ROOT / "VERSION").read_text().strip(), "错误数", errors)
    return int(errors != 0)


if __name__ == "__main__":
    sys.exit(main())
