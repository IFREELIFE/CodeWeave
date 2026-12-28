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
    r"""\bproject\(\s*(?P<quote>["']):(?P<path>[\w.:-]+)(?P=quote)\s*\)"""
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
            groups = (data.get(k, {}) for k in ("dependencies", "dev-dependencies", "build-dependencies"))
            if name == "pyproject.toml":
                tool = data.get("tool", {})
                groups = (tool.get("uv", {}).get("sources", {}), tool.get("poetry", {}).get("dependencies", {}))
            for deps in groups:
                if isinstance(deps, dict):
                    for spec in deps.values():
                        if isinstance(spec, dict) and "path" in spec:
                            request("path", spec["path"])
                        elif isinstance(spec, dict) and spec.get("workspace") is True:
                            request("inherited", None)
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
