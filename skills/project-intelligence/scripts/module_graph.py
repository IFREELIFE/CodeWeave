"""Collect local dependency candidates from the scanner's in-memory manifests."""
from collections import Counter, defaultdict
from pathlib import PurePosixPath
import posixpath
import re
import xml.etree.ElementTree as ET


GRADLE_TOKEN = re.compile(
    r'//[^\n]*|/\*|"""[\s\S]*?(?:"""|\Z)|'
    r"'''[\s\S]*?(?:'''|\Z)|"
    r'"(?:\\.|[^"\\])*"|'
    r"'(?:\\.|[^'\\])*'|"
    r"""\bproject\(\s*(?:path\s*[:=]\s*)?(?P<quote>["']):(?P<path>[\w.:-]+)(?P=quote)\s*\)"""
)
KOTLIN_MARKER = re.compile(r"/\*|\*/")
GROOVY_MARKER = re.compile(r"\*/")


def gradle_refs(data, *, kotlin=False):
    # Skip strings as whole tokens. Inside a comment only delimiters matter.
    pos = 0
    markers = KOTLIN_MARKER if kotlin else GROOVY_MARKER
    while match := GRADLE_TOKEN.search(data, pos):
        pos = match.end()
        if match[0] == "/*":
            depth = 1
            for marker in markers.finditer(data, pos):
                pos = marker.end()
                depth += 1 if marker[0] == "/*" else -1
                if not depth:
                    break
            else:
                return
        elif match["path"]:
            yield match["path"].replace(":", "/")


class LocalDependencies:
    def __init__(self):
        self.names = defaultdict(set)
        self.requests = []
        self.gradle_roots = set()
        self.gradle_modules = set()
        self.cargo_roots = {}

    def collect(self, source, name, data):
        def request(kind, target):
            if len(self.requests) >= 30000:
                raise ValueError("dependency budget")
            self.requests.append((source, name, kind, target))

        if name == "package.json":
            package = data.get("name")
            if isinstance(package, str) and package:
                self.names[("workspace", package)].add(source)
            for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
                deps = data.get(section)
                if not isinstance(deps, dict):
                    continue
                for dep, spec in deps.items():
                    if not isinstance(spec, str):
                        continue
                    if spec.startswith(("file:", "link:")):
                        request("path", spec.split(":", 1)[1])
                    elif spec.startswith("workspace:"):
                        value = spec[10:]
                        if value.startswith(("./", "../")):
                            request("path", value)
                        else:
                            request("workspace", value.rsplit("@", 1)[0] if "@" in value[1:] else dep)
        elif name in {"Cargo.toml", "pyproject.toml"}:
            sections = ("dependencies", "dev-dependencies", "build-dependencies")
            groups = [data.get(k, {}) for k in sections]
            if name == "Cargo.toml":
                workspace = data.get("workspace")
                if isinstance(workspace, dict):
                    self.cargo_roots[source] = workspace
                targets = data.get("target", {})
                if isinstance(targets, dict):
                    for table in targets.values():
                        if isinstance(table, dict):
                            groups.extend(table.get(k, {}) for k in sections)
            if name == "pyproject.toml":
                tool = data.get("tool", {})
                poetry = tool.get("poetry", {})
                groups = [tool.get("uv", {}).get("sources", {}), poetry.get("dependencies", {})]
                if isinstance(poetry.get("group"), dict):
                    groups.extend(v.get("dependencies", {}) for v in poetry["group"].values()
                                  if isinstance(v, dict))
            for deps in groups:
                if isinstance(deps, dict):
                    for dep, specs in deps.items():
                        for spec in (specs if isinstance(specs, list) else [specs]):
                            if isinstance(spec, dict) and "path" in spec:
                                request("path", spec["path"])
                            elif isinstance(spec, dict) and spec.get("workspace") is True:
                                request("inherited", dep)
        elif name.startswith("settings.gradle"):
            self.gradle_roots.add(source)
        elif name.startswith("build.gradle"):
            self.gradle_modules.add(source)
            for ref in gradle_refs(data, kotlin=name.endswith(".kts")):
                request("gradle", ref)
        elif name == "pom.xml":
            if re.search(r"<!\s*(DOCTYPE|ENTITY)", data, re.I):
                raise ValueError("declarations")
            try:
                doc = ET.fromstring(data)
            except ET.ParseError as exc:
                raise ValueError("pom") from exc
            group = doc.findtext("{*}groupId") or doc.findtext("{*}parent/{*}groupId")
            artifact = doc.findtext("{*}artifactId")
            if group and artifact and "$" not in group + artifact:
                self.names[("maven", (group.strip(), artifact.strip()))].add(source)
            for dep in doc.findall("{*}dependencies/{*}dependency"):
                pair = tuple(dep.findtext("{*}" + k, "").strip() for k in ("groupId", "artifactId"))
                if any("$" in part or not part for part in pair):
                    request("inherited", None)
                else:
                    request("maven", pair)

    def resolve(self, modules):
        known = {m["path"]: m["manifests"] for m in modules}
        graph = {key: set() for key in known}
        unresolved, edges = Counter(), set()
        for source, name, kind, target in self.requests:
            dest = None
            if name == "Cargo.toml" and kind == "inherited":
                member = PurePosixPath(source)
                base = next((p.as_posix() for p in (member, *member.parents)
                             if p.as_posix() in self.cargo_roots), None)
                if base is not None:
                    ws = self.cargo_roots[base]
                    deps = ws.get("dependencies", {})
                    members = ws.get("members", [])
                    rel = member.relative_to(base).as_posix()
                    if (isinstance(deps, dict) and isinstance(members, list)
                            and (rel in members or source == base)
                            and not ws.get("exclude")):
                        spec = deps.get(target)
                        value = spec.get("path") if isinstance(spec, dict) else None
                        if isinstance(value, str) and value and ":" not in value and value[0] not in "/\\":
                            path = posixpath.normpath(posixpath.join(base, value.replace("\\", "/")))
                            if name in known.get(path, ()):
                                dest = path
            if kind == "path" and isinstance(target, str) and target:
                value = target.replace("\\", "/")
                if not value.startswith("/") and ":" not in value:
                    path = posixpath.normpath(posixpath.join(source, value))
                    if name in known.get(path, ()):
                        dest = path
            elif kind == "gradle":
                parent = PurePosixPath(source)
                base = next((p.as_posix() for p in (parent, *parent.parents)
                             if p.as_posix() in self.gradle_roots), None)
                if base is not None:
                    path = posixpath.normpath(posixpath.join(base, target))
                    if path in self.gradle_modules:
                        dest = path
            elif kind in {"workspace", "maven"}:
                candidates = self.names.get((kind, target), set())
                if not candidates and kind == "maven":
                    continue
                if len(candidates) == 1:
                    dest = next(iter(candidates))
            if dest is None or dest == source:
                unresolved[(source, name, kind)] += 1
            else:
                graph[source].add(dest)
                edges.add((source, dest, name, kind))
        return dict(graph={k: sorted(v) for k, v in graph.items()},
                    evidence=[dict(consumer=s, provider=d, manifest=n, kind=k) for s, d, n, k in sorted(edges)],
                    unresolved=[dict(consumer=s, manifest=n, kind=k, count=c)
                                for (s, n, k), c in sorted(unresolved.items())])
