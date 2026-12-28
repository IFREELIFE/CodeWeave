"""Probe a trusted CodeWeave checkout using synthetic, local-only inputs."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

UNSAFE_POOL = """class Pool:
    def __init__(self, n):
        self.n = n
        self.seen = {}
    @property
    def balance(self):
        return self.n
    def take(self, key, units):
        if type(units) is not int or units < 1:
            raise ValueError()
        if key in self.seen:
            amount, balance = self.seen[key]
            if units != amount:
                raise KeyError()
            return balance
        if self.n < units:
            raise BufferError()
        remaining = self.n - units
        self.seen[key] = units, remaining
        self.n = remaining
        return remaining
"""


def probe(repo):
    sys.path.insert(0, str(repo / "scripts"))
    import compare as c
    import install
    import preflight
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp).resolve()
        library = home / "source"
        (library / "skills").mkdir(parents=True)
        index = library / "INDEX.md"
        index.write_text("example")
        args = (library, home, home / ".codex")
        install.configure("install", *args)
        index.unlink()
        try:
            install.configure("status", *args)
        except ValueError:
            results["missing_index_detected"] = True
        else:
            results["missing_index_detected"] = False
        finally:
            install.configure("uninstall", *args)
        detected = 0
        for key, sep in [('"api_key"', ":"), ('"password"', ":"), ("'secret-key'", ":"),
                         ('"access_token"', "="), ("password", "="), ("api-key", ":")]:
            blob = (key + sep + ' "' + "example" * 4 + '"').encode()
            try:
                preflight.inspect("settings.txt", blob)
            except ValueError as exc:
                assert "example" not in str(exc)
                detected += 1
        results["sensitive_fields_of_6"] = detected
        trial = home / "cases"
        frozen = c.prepare(trial, repo, repo, 19, "fixture", "offline", "none")
        plan = c.verify_plan(trial, frozen)
        jobs = {j["case"]: j for j in plan["jobs"] if j["arm"] == "B"}
        for case, data in [("gui", {"ui.rs": "pub struct Ui;"}),
                           ("concurrency", {"pool.py": UNSAFE_POOL})]:
            job = jobs[case]
            c.write(trial / job["id"] / "answer.json", data)
            outcome = c.grade(trial, job)
            results[case] = outcome["status"]
        # Only malformed documents and a final well-formed submission for this part.
        series = home / "series"
        code = c.prepare(series, repo, repo, 41, "fixture", "offline", "none")
        tasks = c.verify_plan(series, code)
        for i, raw in enumerate([b'{"cut":', b'{"x":1,"x":2}', b'\xff'], 1):
            (series / f"{i:04d}" / "answer.json").write_bytes(raw)
        c.write(series / "0024/answer.json", {})
        try:
            report = c.evaluate(series, code, c.receipt(series, tasks))
        except (ValueError, RecursionError):
            results["malformed_isolated"] = False
        else:
            results["malformed_isolated"] = (len(report["rows"]) == 24 and
                all(report["rows"][i]["status"] == "invalid" for i in (0, 1, 2, 23)))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trusted_root", type=Path)
    args = parser.parse_args()
    print(json.dumps(probe(args.trusted_root.resolve(strict=True)), sort_keys=True))
