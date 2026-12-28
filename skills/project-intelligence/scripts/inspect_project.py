"""Bounded, read-only module inventory. No project imports, build tools or Git calls."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import tomllib

LocalDependencies = runpy.run_path(str(Path(__file__).with_name("module_graph.py")))["LocalDependencies"]

MANIFESTS = {
    "pom.xml": "Maven", "build.gradle": "Gradle", "build.gradle.kts": "Gradle",
    "settings.gradle": "Gradle", "settings.gradle.kts": "Gradle",
    "Cargo.toml": "Cargo", "package.json": "npm ecosystem",
    "pnpm-workspace.yaml": "pnpm",
    "pyproject.toml": "Python packaging", "requirements.txt": "pip",
    "setup.py": "Python packaging", "setup.cfg": "Python packaging", "Pipfile": "Pipenv",
}
TOOL_HINTS = {"pnpm-lock.yaml": "pnpm", "package-lock.json": "npm", "yarn.lock": "Yarn",
              "tsconfig.json": "TypeScript config", "uv.lock": "uv", "poetry.lock": "Poetry",
              "gradlew": "Gradle wrapper", "mvnw": "Maven wrapper"}
LANG = {".java": "Java", ".kt": "Kotlin", ".py": "Python", ".rs": "Rust",
        ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".mts": "TypeScript", ".cts": "TypeScript"}
SKIP = {"node_modules", "target", "build", "dist", "out", "vendor", "coverage", "generated",
        "__pycache__", "venv", "site-packages", "obj", "bower_components"}
MAX_FILES = 30000
MAX_BYTES = 256 * 1024
MAX_TOTAL = 8 * 1024 * 1024


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0)
                                              & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def inspect_project(root):
    root = Path(root).absolute()
    if ".." in root.parts or any(linked(p.lstat()) for p in [*reversed(root.parents), root]):
        raise ValueError("请提供不含链接或上级跳转的真实项目路径")
    if not root.is_dir():
        raise ValueError("请指定项目目录")
    modules, warnings = [], []
    links = LocalDependencies()
    remaining, budget, skipped = MAX_FILES, MAX_TOTAL, 0

    def warn(message):
        if len(warnings) < 20:
            warnings.append(message)

    def read(path):
        nonlocal budget
        if not budget:
            warn("已达到内容读取上限")
            return ""
        try:
            limit = min(MAX_BYTES, budget)
            with path.open("rb") as stream:
                data = stream.read(limit + 1)
            budget -= min(len(data), limit)
            if len(data) <= limit:
                return data.decode("utf-8-sig")
        except (OSError, UnicodeError):
            pass
        warn("无法读取或文件过大 " + path.relative_to(root).as_posix())
        return ""

    def module(directory, markers):
        item = dict(path=directory.relative_to(root).as_posix(), manifests=markers,
                    tools=sorted({MANIFESTS[m] for m in markers}), languages={}, frameworks={},
                    entry_candidates=[], tests=[], versions={}, workspaces=False)
        modules.append(item)
        for name in markers:
            path = directory / name
            try:
                if name == "package.json":
                    pkg = json.loads(read(path))
                    if not isinstance(pkg, dict):
                        raise ValueError()
                    links.collect(item["path"], name, pkg)
                    item["workspaces"] |= bool(pkg.get("workspaces"))
                    scripts = pkg.get("scripts")
                    if isinstance(scripts, dict):
                        item["script_names"] = [k for k in ("build", "dev", "test", "lint", "typecheck", "start")
                                                if isinstance(scripts.get(k), str) and scripts[k].strip()]
                    for key in ("dependencies", "devDependencies", "peerDependencies"):
                        deps = pkg.get(key)
                        if isinstance(deps, dict):
                            for dep, label in (("vue", "Vue"), ("nuxt", "Nuxt"), ("express", "Express"),
                                               ("vite", "Vite"), ("vitest", "Vitest"), ("jest", "Jest"),
                                               ("vue-router", "Vue Router"), ("pinia", "Pinia"),
                                               ("@nestjs/core", "NestJS"), ("fastify", "Fastify")):
                                if dep in deps:
                                    item["frameworks"][label] = name
                    engines = pkg.get("engines")
                    if isinstance(engines, dict):
                        version(item, "Node.js", engines.get("node"))
                elif name in {"Cargo.toml", "pyproject.toml"}:
                    obj = tomllib.loads(read(path))
                    links.collect(item["path"], name, obj)
                    if name == "Cargo.toml":
                        item["workspaces"] |= "workspace" in obj
                        version(item, "Rust", obj.get("package", {}).get("rust-version"))
                        if "package" in obj:
                            item["languages"]["Rust"] = name
                            deps = obj.get("dependencies", {})
                            if not isinstance(deps, dict):
                                raise ValueError("dependencies")
                            crates = {(v.get("package", k) if isinstance(v, dict) else k)
                                      for k, v in deps.items()
                                      if not isinstance(v, dict) or isinstance(v.get("package", k), str)}
                            for k, label in (("tokio", "Tokio"), ("axum", "Axum"), ("actix-web", "Actix Web"),
                                             ("egui", "egui"), ("eframe", "eframe"), ("iced", "iced"),
                                             ("slint", "Slint"), ("tauri", "Tauri")):
                                if k in crates:
                                    item["frameworks"][label] = name
                    else:
                        project = obj.get("project", {})
                        version(item, "Python", project.get("requires-python"))
                        if project or "poetry" in obj.get("tool", {}):
                            item["languages"]["Python"] = name
                        deps = project.get("dependencies", [])
                        if isinstance(deps, list):
                            python_hints(item, name, deps)
                elif name == "requirements.txt":
                    python_hints(item, name, read(path).splitlines())
                elif name in {"build.gradle", "build.gradle.kts", "pom.xml"}:
                    config = read(path)
                    if "org.springframework.boot" in config:
                        item["frameworks"]["Spring Boot"] = name
                    if re.search(r"com\.android\.(?:application|library)\b", config):
                        item["frameworks"]["Android"] = name
                    java = re.search(r"(?:<java\.version>|<maven\.compiler\.release>|JavaLanguageVersion\.of\()\s*(\d+(?:\.\d+)*)", config)
                    if java:
                        version(item, "Java", java[1])
                    if name != "pom.xml" or re.search(r"<(?:\w+:)?project\b", config):
                        links.collect(item["path"], name, config)
                elif name.startswith("settings.gradle") or name == "pnpm-workspace.yaml":
                    item["workspaces"] = True
                    links.collect(item["path"], name, None)
            except (ValueError, TypeError, AttributeError, RecursionError):
                warn("配置需复核 " + path.relative_to(root).as_posix())
        return item

    def python_hints(item, name, deps):
        labels = {"fastapi": "FastAPI", "pydantic": "Pydantic", "sqlalchemy": "SQLAlchemy", "django": "Django"}
        for dep in deps:
            if isinstance(dep, str) and (match := re.match(r"\s*([\w.-]+)(?=\s|$|[!<>=~;\[])", dep)):
                label = labels.get(match[1].lower())
                if label:
                    item["frameworks"][label] = name

    def version(item, label, value):
        if isinstance(value, str) and re.fullmatch(r"[vV0-9.* >=<~^|,!-]{1,48}", value):
            if label in item["versions"] and item["versions"][label] != value:
                item["versions"][label] = None
                warn("版本线索冲突 " + item["path"] + " " + label)
            else:
                item["versions"][label] = value

    def source(item, path):
        name = path.name
        rel = path.relative_to(root / item["path"]).as_posix()
        lang = LANG.get(path.suffix)
        if name == "AndroidManifest.xml":
            item["frameworks"].setdefault("Android", rel)
        if name.endswith(".vue"):
            item["frameworks"]["Vue"] = rel
            tags = re.findall(r"<script\b([^>]*)>", read(path), flags=re.I)
            for attrs in tags:
                match = re.search(r"""\blang\s*=\s*["']([^"']+)["']""", attrs)
                language = LANG.get("." + match[1]) if match else "JavaScript"
                if language:
                    item["languages"].setdefault(language, rel)
        if not lang or name.endswith(".d.ts") or ".config." in name:
            return
        # Prefer a concrete source path over packaging hints.
        if item["languages"].get(lang) in (None, "pyproject.toml", "Cargo.toml"):
            item["languages"][lang] = rel
        if len(item["entry_candidates"]) < 6 and (
                path.stem.lower() in {"main", "index", "app", "__main__", "server", "mainactivity"}
                or (lang == "Rust" and rel.startswith("src/bin/"))
                or path.stem.endswith("Application")):
            item["entry_candidates"].append(rel)
        if len(item["tests"]) < 4 and re.search(
                r"(^|/)(tests?/|test_)|[.](spec|test)[.]|Tests?[.]\w+$|_test\.py$", rel):
            item["tests"].append(rel)

    def walk(folder, parent, depth):
        nonlocal remaining, skipped
        if depth > 32:
            warn("已达到深度上限")
            return
        files, folders = [], []
        try:
            with os.scandir(folder) as children:
                for entry in children:
                    if remaining <= 0:
                        warn("已达到目录项上限")
                        break
                    remaining -= 1
                    if entry.name.startswith(".") or entry.name.casefold() in SKIP:
                        continue
                    # DirEntry.stat() can report zero links for normal files on Windows.
                    try:
                        info = os.lstat(entry.path)
                    except OSError:
                        warn("无法检查目录项 " + (folder / entry.name).relative_to(root).as_posix())
                        continue
                    if linked(info):
                        skipped += 1
                    elif stat.S_ISDIR(info.st_mode):
                        folders.append(entry.name)
                    elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                        files.append(entry.name)
                    else:
                        skipped += 1
        except OSError:
            warn("目录未完整读取 " + folder.relative_to(root).as_posix())
        markers = sorted(set(files).intersection(MANIFESTS))
        item = module(folder, markers) if markers or parent is None else parent
        hints = {TOOL_HINTS[f] for f in files if f in TOOL_HINTS}
        if hints:
            item["tools"] = sorted(set(item["tools"]) | hints)
        for name in sorted(files):
            source(item, folder / name)
        for child in sorted(folders):
            if remaining <= 0:
                warn("已达到目录项上限")
                break
            walk(folder / child, item, depth + 1)

    walk(root, None, 0)
    for item in modules:
        # No build commands or arbitrary package script bodies are returned.
        hints = [k.lower() for k in item["languages"]]
        if "Vue" in item["frameworks"]:
            hints.append("vue")
        item["stack_hints"] = sorted(set(hints))
    return dict(modules=modules, warnings=warnings, skipped_links_or_special=skipped,
                dependencies=links.resolve(modules))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_project(args.root), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
