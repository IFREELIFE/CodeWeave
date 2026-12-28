"""Read a project-owned acceptance plan and evidence. No execution, uploads or writes."""
import argparse
from collections import Counter
import hashlib
import json
import posixpath
from pathlib import Path
import re
import stat
import xml.etree.ElementTree as ET


def token(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", value))


def read(path, limit, expected=None, seen=None):
    path = Path(path).absolute()
    if ".." in path.parts:
        raise ValueError("path")
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("link")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
        raise ValueError("file")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("size")
    digest = hashlib.sha256(data).hexdigest()
    if seen is not None:
        if digest in seen:
            raise ValueError("duplicate report content")
        seen.add(digest)
    if expected is not None and digest != expected:
        raise ValueError("report digest")
    return data.decode("utf-8-sig")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def load(path):
    return json.loads(read(path, 1 << 20), object_pairs_hook=unique)


def tag(element):
    return element.tag.rsplit("}", 1)[-1]


class ReportTree(ET.TreeBuilder):
    """Node emits outcomes for parents only in its run summary, outside testcase."""

    def __init__(self):
        super().__init__()
        self.totals = {}

    def comment(self, text):
        match = re.fullmatch(r"\s*(tests|pass|fail|cancelled|skipped|todo)\s+(\d+)\s*", text)
        if match:
            if match[1] in self.totals:
                raise ValueError("duplicate run totals")
            self.totals[match[1]] = int(match[2])


def junit(path, expected=None, *, seen_reports=None, node=False):
    raw = read(path, 8 << 20, expected, seen_reports)
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)|\x00", raw, re.I):
        raise ValueError("declaration")
    tree = ReportTree()
    root = ET.fromstring(raw, parser=ET.XMLParser(target=tree))
    seen = set()
    ignored = {"properties", "system-out", "system-err"}
    common = {"name", "id", "time", "timestamp", "file", "line", "url", "hostname", "package",
              "status", "result", "disabled", "assertions"}
    suite_fields = common | {"tests", "failures", "errors", "skipped"}
    case_fields = common | {"classname", "class"}

    def metadata(element):
        if tag(element) not in ignored:
            raise ValueError("unsupported report")
        if any(tag(element) != "properties" or tag(e) != "property" or len(e) for e in element):
            raise ValueError("metadata")

    def suite(node, group, depth):
        if depth > 48 or tag(node) not in {"testsuites", "testsuite"}:
            raise ValueError("suite")
        if (node.attrib.keys() - suite_fields or node.get("disabled", "0") != "0"
                or node.get("status", "passed") not in {"passed", "run"}
                or node.get("result", "completed") not in {"passed", "completed"}):
            raise ValueError("suite status")
        group = group + (node.get("name", ""),)
        counts = Counter()
        for child in node:
            name = tag(child)
            if name in {"testsuites", "testsuite"}:
                counts.update(suite(child, group, depth + 1))
            elif name == "testcase":
                file = posixpath.normpath(child.get("file", "").strip().replace("\\", "/"))
                identity = (group, file, child.get("classname", child.get("class", "")),
                            child.get("name", "").strip())
                if not identity[-1] or identity in seen:
                    raise ValueError("test identity")
                seen.add(identity)
                markers = []
                for element in child:
                    if tag(element) in ignored:
                        metadata(element)
                    else:
                        if len(element):
                            raise ValueError("nested outcome")
                        markers.append(tag(element))
                if len(markers) > 1 or set(markers) - {"failure", "error", "skipped"}:
                    raise ValueError("test outcome")
                outcome = markers[0] if markers else "passed"
                # Node duplicates the failure message as an attribute and a child.
                allowed = case_fields | set(markers)
                if child.attrib.keys() - allowed or child.get("disabled", "false") not in {"0", "false"}:
                    raise ValueError("case attributes")
                status = child.get("status", "run").lower()
                if (status not in {"run", "passed", "notrun", "skipped", "failed", "error"}
                        or (child.get("result") is not None and child.get("result") not in {"completed", outcome})
                        or (status == "passed" and outcome != "passed")
                        or (status in {"notrun", "skipped"} and outcome != "skipped")
                        or (status in {"failed", "error"} and outcome not in {"failure", "error"})):
                    raise ValueError("status")
                counts[outcome] += 1
            else:
                metadata(child)
        if not counts:
            raise ValueError("empty suite")
        for key, value in (("tests", sum(counts.values())), ("failures", counts["failure"]),
                           ("errors", counts["error"]), ("skipped", counts["skipped"])):
            attr = node.get(key)
            if attr is not None and (not attr.isdecimal() or int(attr) != value):
                raise ValueError("counts")
        return counts

    counts = suite(root, (), 0)
    failed = counts["failure"] + counts["error"]
    skipped = counts["skipped"]
    totals = tree.totals
    if totals or node:
        if (set(totals) != {"tests", "pass", "fail", "cancelled", "skipped", "todo"}
                or totals["tests"] != sum(v for k, v in totals.items() if k != "tests")
                or totals["pass"] < counts["passed"]):
            raise ValueError("inconsistent run totals")
        # A parent isn't another leaf assertion. Never increase the pass count.
        failed = max(failed, totals["fail"] + totals["cancelled"])
        skipped = max(skipped, totals["skipped"] + totals["todo"])
    return dict(passed=counts["passed"], failed=failed, skipped=skipped)


def validate(doc):
    if (not isinstance(doc, dict) or set(doc) != {"revision", "checks"} or not token(doc["revision"])
            or not isinstance(doc["checks"], dict) or len(doc["checks"]) > 1000):
        raise ValueError("document")
    for key, item in doc["checks"].items():
        if not token(key) or not isinstance(item, dict) or not token(item.get("kind")):
            raise ValueError("check")
    return doc["checks"]


def assess(plan, results, reports=None, *, digests=None):
    required = validate(plan)
    observed = validate(results)
    reports = reports or {}
    if not required or not set(reports) <= required.keys():
        raise ValueError("scope")
    revision_ok = plan["revision"] == results["revision"]
    extra = sorted(observed.keys() - required.keys())
    details = {}
    used, sources, contents = set(), set(), set()
    for key, rule in required.items():
        if (set(rule) != {"minimum", "kind", "source"} or rule["source"] not in ("summary", "junit")
                or type(rule["minimum"]) is not int or rule["minimum"] < 1):
            raise ValueError("rule")
        if key in reports and rule["source"] != "junit":
            raise ValueError("unexpected report")
        item = observed.get(key)
        issues, counts = [], {}
        if not revision_ok:
            issues.append("revision")
        if item is None:
            issues.append("missing")
        else:
            if item["kind"] != rule["kind"]:
                issues.append("kind")
            if not isinstance(item.get("evidence"), str) or not item["evidence"].strip():
                issues.append("evidence")
            else:
                source = item["evidence"].strip()
                if source in sources:
                    raise ValueError("use a distinct evidence locator for each check")
                sources.add(source)
            if rule["source"] == "junit":
                if set(item) - {"kind", "evidence", "exit_code"}:
                    raise ValueError("unexpected fields")
                if type(item.get("exit_code")) is not int or item["exit_code"] != 0:
                    issues.append("process")
                if key not in reports:
                    issues.append("report")
                else:
                    path = Path(reports[key]).absolute()
                    if path in used:
                        raise ValueError("reused report")
                    used.add(path)
                    counts = junit(path, (digests or {}).get(key), seen_reports=contents,
                                   node=rule["kind"].casefold() in {"node", "nodejs", "node.js"})
            else:
                fields = ("passed", "failed", "skipped")
                if (set(item) - {"kind", "evidence", *fields}
                        or any(type(item.get(k)) is not int or item[k] < 0 for k in fields)):
                    raise ValueError("counts")
                counts = {k: item[k] for k in fields}
            if counts:
                if counts["failed"]:
                    issues.append("failed")
                if counts["skipped"]:
                    issues.append("skipped")
                if counts["passed"] < rule["minimum"]:
                    issues.append("insufficient")
        details[key] = {"issues": issues, **counts}
    passed = sum(not v["issues"] for v in details.values())
    return dict(ok=not extra and passed == len(required), revision_ok=revision_ok,
                passed_checks=passed, required_checks=len(required), unexpected=extra, checks=details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--junit", nargs=2, action="append", default=[], metavar=("ID", "XML"))
    args = parser.parse_args()
    try:
        result = assess(load(args.plan), load(args.results), unique(args.junit))
    except (OSError, ValueError, RecursionError, ET.ParseError):
        parser.error("检查文件格式、路径、重复项、用例身份和报告计数")
    print(json.dumps(result))
    raise SystemExit(int(not result["ok"]))
