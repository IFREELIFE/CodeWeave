"""Release checks and offline verification. Does not install or execute remote code."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen

import yaml

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = {
    "agent-reach": ("Panniantong/Agent-Reach", "agent-reach.zip", "agent-reach-{}.zip"),
    "open-code-review-delegate": ("alibaba/open-code-review", "opencodereview-windows-amd64.exe", "ocr-{}.exe"),
}
WEB = "modern-web-guidance"
REFERENCE_MODULES = {
    "systematic-debugging": ("debugging-wizard",),
    "automated-testing": ("test-master", "playwright-expert"),
    "database-engineering": ("database-optimizer", "sql-pro"),
}
JEFFALLAN = ("backend-architecture", *REFERENCE_MODULES)
PROJECTS = {
    "project-creation": "arjunprabhulal/agent-skills",
    "project-intelligence": "github/awesome-copilot",
    "project-planning": "github/spec-kit",
}
SNAPSHOTS = {"ui-ux-pro-max": "nextlevelbuilder/ui-ux-pro-max-skill",
             **PROJECTS,
             **dict.fromkeys(JEFFALLAN, "Jeffallan/claude-skills")}


def check_pins(config):
    for name, repo in SNAPSHOTS.items():
        item = config[name]
        if item["source"] != repo or not re.fullmatch("[0-9a-f]{40}", item["version"]):
            raise ValueError(f"来源或固定提交无效 {name}")
    if len({config[name]["version"] for name in JEFFALLAN}) != 1:
        raise ValueError("Jeffallan 各模块需要使用同一份固定快照")
    if config["project-planning"].get("shared_snapshot") != "backend-architecture":
        raise ValueError("项目规划的验收资料须与后端架构共用 Jeffallan 快照")
    for name in (*JEFFALLAN, *PROJECTS):
        if config[name].get("network") != "offline":
            raise ValueError(f"参考资料必须离线使用 {name}")


def settings(root=ROOT):
    return yaml.safe_load((root / "config/manifest.yaml").read_text(encoding="utf8"))["skills"]


def version(text):
    if not isinstance(text, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", text):
        raise ValueError("需要稳定版本号 x.y.z")
    return tuple(map(int, text.removeprefix("v").split(".")))


def artifact(name, item):
    repo, asset, template = BUNDLES[name]
    v = item["version"]
    version(v)
    if item["source"] != repo or not re.fullmatch("[0-9a-f]{64}", item["sha256"]):
        raise ValueError(f"无效来源或校验值 {name}")
    return template.format(v), f"https://github.com/{repo}/releases/download/v{v}/{asset}"


def latest(name):
    if name in SNAPSHOTS:
        url = f"https://api.github.com/repos/{SNAPSHOTS[name]}/commits/HEAD"
        with urlopen(Request(url, headers={"User-Agent": "MySkills-release-check"}), timeout=18) as res:
            sha = json.loads(res.read(4_000_000))["sha"]
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("提交号无效")
        return sha
    url = ("https://registry.npmjs.org/modern-web-guidance/latest" if name == WEB else
           f"https://api.github.com/repos/{BUNDLES[name][0]}/releases/latest")
    with urlopen(Request(url, headers={"User-Agent": "MySkills-release-check"}), timeout=18) as res:
        data = json.loads(res.read(2_000_000))
    v = data["version" if name == WEB else "tag_name"]
    version(v)
    return v.removeprefix("v")


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"文件校验不一致 {path.name}")


def vendor_check(root=ROOT):
    records = (root / "config/vendor.sha256").read_text(encoding="utf8").splitlines()
    if not records:
        raise ValueError("缺少资源指纹")
    names = set()
    for record in records:
        digest, name = record.split("  ", 1)
        names.add(name)
        path = (root/name).resolve()
        if not path.is_relative_to((root / "vendor").resolve()):
            raise ValueError("校验路径越界")
        verify(path, digest)
    actual = {p.relative_to(root).as_posix() for p in (root / "vendor").rglob("*")
              if p.is_file() and p != root / "vendor/TOOLS.md"}
    if names != actual or len(names) != len(records):
        raise ValueError(f"第三方资源清单有变化 {sorted(names ^ actual)[:5]}")
    return len(records)


def locked(root=ROOT):
    rows = (root/"vendor/agent-reach/dependencies-win-x64.txt").read_text(encoding="utf8").splitlines()
    deps = {}
    for line in rows:
        if not re.fullmatch(r"[\w.-]+==[\w.+-]+", line):
            raise ValueError("依赖必须固定至确切版本")
        key, value = line.split("==")
        deps[key] = value
    return deps


def check_environment(python, root=ROOT):
    deps = locked(root)
    deps["agent-reach"] = settings(root)["agent-reach"]["version"]
    code = ("import importlib.metadata as m, json, sys\n"
            "print(json.dumps({k:m.version(k) for k in sys.argv[1:]}))")
    info = subprocess.run([python, "-I", "-B", "-c", code, *deps], capture_output=True, timeout=30)
    if info.returncode:
        raise RuntimeError(info.stderr.decode("utf8", "replace")[-240:])
    current = json.loads(info.stdout)
    drift = [k for k in deps if deps[k] != current.get(k)]
    if drift:
        raise ValueError(f"运行版本漂移 {drift}")
    return len(deps)


def dependencies(root=ROOT, *, portable=False):
    if sys.version_info < (3, 11):
        raise ValueError("需要 Python 3.11+")
    git = subprocess.check_output(["git", "--version"], timeout=10).decode()
    if tuple(map(int, re.search(r"(\d+)\.(\d+)", git).groups())) < (2, 41):
        raise ValueError("需要 Git 2.41+")
    if not portable or sys.platform == "win32":
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "exit 0"],
                       check=True, timeout=15)
    config = settings(root)
    check_pins(config)
    used = {d for item in config.values() for d in item.get("dependencies", [])}
    unknown = used - {"python", "git", "node", "powershell", "reach", "ocr"}
    if unknown:
        raise ValueError(f"缺少依赖检查规则 {unknown}")
    if portable:
        for name in BUNDLES:
            artifact(name, config[name])
        return f"Python {sys.version.split()[0]} / {git.strip()} / {len(locked(root))} 个可选依赖已锁定"
    return check_environment(root/".runtime/reach/Scripts/python.exe", root)


def policies(root=ROOT):
    config = yaml.safe_load((root/"config/policies.yaml").read_text(encoding="utf8"))
    for name, key, expected in [("open-code-review-delegate", "mode", "delegate"),
                                ("open-code-review-delegate", "publish", False),
                                ("modern-web-guidance", "telemetry", False),
                                ("ui-ux-pro-max", "mode", "offline_stdout"),
                                ("ui-ux-pro-max", "overwrite", False),
                                ("ui-ux-pro-max", "html_preview", False),
                                *((name, "mode", "reference_only") for name in JEFFALLAN),
                                ("project-intelligence", "mode", "read_only"),
                                ("project-creation", "mode", "separate_target"),
                                ("project-creation", "overwrite", False),
                                ("project-planning", "mode", "local_plan"),
                                ("project-planning", "publish", False),
                                *(("maintenance", key, False) for key in ("auto_install", "auto_update", "git_push"))]:
        if type(config[name][key]) is not type(expected) or config[name][key] != expected:
            raise ValueError(f"不支持放宽 {name}.{key}")
    if type(config["maintenance"]["statistics"]) is not bool:
        raise ValueError("statistics 必须为布尔值")
    return config
