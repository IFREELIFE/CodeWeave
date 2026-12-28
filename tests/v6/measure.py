"""Compare trusted CodeWeave trees with the same v6 task and dependency inputs."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import tempfile

EDGES = {"worker": ["core", "win"], "jvm/app": ["jvm/lib"],
         "jvm/cli": ["jvm/lib"], "api": ["a", "b"]}
FIXTURE = {
    "Cargo.toml": '[workspace]\nmembers=["worker","core"]\n[workspace.dependencies]\ncore={path="core"}',
    "worker/Cargo.toml": """[dependencies]
core={workspace=true}
[target.'cfg(windows)'.dependencies]
w={path="../win"}
""",
    "core/Cargo.toml": '[package]\nname="core"',
    "win/Cargo.toml": '[package]\nname="w"',
    "jvm/settings.gradle.kts": 'include(":app", ":cli", ":lib")',
    "jvm/app/build.gradle.kts": 'implementation(project(path = ":lib"))',
    "jvm/cli/build.gradle": "implementation(project(path: ':lib'))",
    "jvm/lib/build.gradle": "",
    "api/pyproject.toml": '[tool.uv.sources]\na=[{path="../a"}]\n[tool.poetry.group.dev.dependencies]\nb={path="../b"}',
    "a/pyproject.toml": '[project]\nname="a"',
    "b/pyproject.toml": '[project]\nname="b"',
}


def observed(root):
    scan = runpy.run_path(str(root / "skills/project-intelligence/scripts/inspect_project.py"))["inspect_project"]
    with tempfile.TemporaryDirectory() as d:
        for rel, body in FIXTURE.items():
            path = Path(d) / rel
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(body, encoding="utf8")
        return scan(Path(d))["dependencies"]["graph"]


def measure(root):
    sys.path.insert(0, str(root / "scripts"))
    import route
    matches = 0
    tasks = json.loads(Path(__file__).with_name("route.json").read_text("utf8"))
    for row in tasks:
        actual = route.suggest(row["task"], offline=row.get("offline", False), stack=row.get("stack", ()))
        matches += [r["primary"] for r in actual] == row["expect"]
    graph = observed(root)
    return {"routed": matches, "tasks": len(tasks),
            "found": sum(dep in graph.get(src, []) for src, deps in EDGES.items() for dep in deps),
            "expected": sum(map(len, EDGES.values())),
            "extra": sum(dep not in EDGES.get(src, []) for src, deps in graph.items() for dep in deps)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trusted_root", type=Path)
    print(json.dumps(measure(parser.parse_args().trusted_root.resolve(strict=True))))
