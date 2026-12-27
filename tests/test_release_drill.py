"""Offline exercise. Fixed release fixtures with simulated latency. No service or network."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from dataclasses import dataclass, replace

WINDOW = Path(__file__).resolve().parents[1] / "skills/performance-engineering/scripts/window.py"
V1, V2 = b"stock:accept-exact", b"stock:reject-exact"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


class Service:
    def __init__(self, blob, stock):
        if blob not in (V1, V2):
            raise ValueError("unrecognised build")
        self.sha, self.stock, self.version = digest(blob), stock, blob

    def health(self):
        return self.sha, self.version in (V1, V2)

    def order(self, key, units=1):
        left = self.stock[key]
        if units <= 0 or left < units or (self.version == V2 and left == units):
            return self.sha, False
        self.stock[key] -= units
        return self.sha, True


@dataclass(frozen=True)
class Evidence:
    sha: str
    ran: int
    passed: bool


def ci(blob, *, boundary=False):
    class Contract(unittest.TestCase):
        def test_reserve(self):
            s = Service(blob, [3])
            self.assertEqual(s.order(0), (digest(blob), True))
            self.assertEqual(s.stock, [2])

        def test_reject(self):
            s = Service(blob, [1])
            self.assertEqual(s.order(0, 2), (digest(blob), False))
            self.assertEqual(s.stock, [1])

        if boundary:
            def test_exact_stock(self):
                s = Service(blob, [1])
                self.assertEqual(s.order(0), (digest(blob), True))
                self.assertEqual(s.stock, [0])

    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(Contract).run(result)
    return Evidence(digest(blob), result.testsRun, result.wasSuccessful() and not result.skipped)


def stage(pinned, evidence, service):
    sha, healthy = service.health()
    if (evidence.sha != pinned or evidence.ran < 2 or not evidence.passed
            or sha != pinned or not healthy):
        raise ValueError("build, CI or health mismatch")
    # Probe an isolated bin and verify the write as well as the response.
    if service.order(-1) != (pinned, True) or service.stock[-1] != 2:
        raise ValueError("business smoke failed")


def metrics(rows):
    p = subprocess.run([sys.executable, "-I", "-B", "-S", str(WINDOW), "--seconds", "60"],
                       input=json.dumps(rows).encode(), capture_output=True, timeout=5, check=True)
    return json.loads(p.stdout)


def evaluate(rows, p95_limit):
    if rows is None:
        return {"state": "collector_missing"}
    m = metrics(rows)
    n, p95 = m["count"], m["success_ms"]["p95"]
    if not n:
        state = "no_data"
    elif m["failures"] or p95 is None or p95 > p95_limit:
        state = "stop"
    elif n < 20:
        state = "hold"
    else:
        state = "pass"
    return {"state": state, "metrics": m, "samples": rows}


def exercise(s, pinned, keys):
    # Deterministic virtual 60 s. No hardware performance claim.
    rows = []
    for i, k in enumerate(keys):
        before = s.stock[k]
        sha, accepted = s.order(k)
        ok = sha == pinned and accepted and s.stock[k] == before - 1
        rows.append({"ok": ok, "ms": 10 + i})
    return rows


def trial():
    old, new = ci(V1), ci(V2)
    # Baseline and candidate receive identical bin distributions.
    # The last isolated bin is reset for each startup probe.
    ledger = ([2] * 16 + [1] * 4) * 2 + [2] * 16 + [3]
    original = ledger.copy()
    active = Service(V1, ledger)
    stage(digest(V1), old, active)
    baseline = evaluate(exercise(active, digest(V1), range(20)), 50)
    if baseline["state"] != "pass":
        raise RuntimeError("unsafe baseline")
    limit = 1.5 * baseline["metrics"]["success_ms"]["p95"]
    report = {"ci": [vars(old), vars(new)], "baseline": baseline, "p95_limit_ms": limit,
              "missing": evaluate(None, limit), "empty": evaluate([], limit)}
    ledger[-1] = 3
    active = Service(V2, ledger)
    stage(digest(V2), new, active)
    report["candidate_health"] = active.health()
    canary = report["canary"] = evaluate(exercise(active, digest(V2), range(20, 40)), limit)
    if canary["state"] != "stop":
        raise RuntimeError("fault injection missed")
    failed = [k for k, row in enumerate(canary["samples"], 20) if not row["ok"]]
    if any(ledger[k] != original[k] for k in failed):
        raise RuntimeError("manual reconciliation needed before retry")
    ledger[-1] = 3
    active = Service(V1, ledger)
    stage(digest(V1), old, active)
    report["restored_health"] = active.health()
    # New 60 s window, 16 fresh operations plus only the confirmed uncommitted retries.
    recovery = evaluate(exercise(active, digest(V1), [*range(40, 56), *failed]), limit)
    if recovery["state"] != "pass" or ledger[:-1] != [q - 1 for q in original[:-1]]:
        raise RuntimeError("recovery failed")
    attempts = sum(w["metrics"]["count"] for w in (baseline, canary, recovery))
    report.update(recovery=recovery, distinct_orders=attempts-len(failed), attempts=attempts,
                  retried=len(failed), reconciled_bins=len(ledger)-1,
                  reinforced_ci=[vars(ci(v, boundary=True)) for v in (V1, V2)])
    return report


class Gates(unittest.TestCase):
    def test_ci_digest_count_and_result(self):
        good = ci(V2)
        for evidence in (ci(V1), replace(good, ran=0), replace(good, passed=False)):
            s = Service(V2, [3])
            with self.assertRaises(ValueError):
                stage(digest(V2), evidence, s)
            self.assertEqual(s.stock, [3])

    def test_wrong_runtime(self):
        with self.assertRaises(ValueError):
            stage(digest(V2), ci(V2), Service(V1, [3]))

    def test_unhealthy(self):
        s = Service(V2, [3])
        s.health = lambda: (digest(V2), False)
        with self.assertRaises(ValueError):
            stage(digest(V2), ci(V2), s)

    def test_wrong_business_build_or_no_write(self):
        for response in (digest(V1), digest(V2)):
            s = Service(V2, [3])
            def reply(k):
                if response != digest(V2):
                    s.stock[k] -= 1
                return response, True
            s.order = reply
            with self.assertRaises(ValueError):
                stage(digest(V2), ci(V2), s)

    def test_no_data_and_true_zero(self):
        self.assertEqual(evaluate(None, 42)["state"], "collector_missing")
        self.assertEqual(evaluate([], 42)["state"], "no_data")
        self.assertIsNone(metrics([])["error_fraction"])
        self.assertEqual(evaluate([{"ok": True, "ms": 0}], 42)["state"], "hold")
        self.assertEqual(evaluate([{"ok": True, "ms": 0}]*20, 42)["state"], "pass")

    def test_latency_and_all_failed(self):
        self.assertEqual(evaluate([{"ok": True, "ms": 43}]*20, 42)["state"], "stop")
        all_failed = evaluate([{"ok": False, "ms": 50}]*20, 42)
        self.assertEqual(all_failed["state"], "stop")
        self.assertEqual(all_failed["metrics"]["error_fraction"], 1)
        self.assertIsNone(all_failed["metrics"]["success_ms"]["p95"])

    def test_privacy(self):
        with self.assertRaises(subprocess.CalledProcessError) as rejected:
            metrics([{"ok": True, "ms": 3, "user": "SYNTHETIC_EXTRA_FIELD"}])
        self.assertNotIn(b"SYNTHETIC_EXTRA_FIELD", rejected.exception.stderr)

    def test_fault_rollback_and_regression(self):
        report = trial()
        self.assertEqual(report["candidate_health"], (digest(V2), True))
        self.assertEqual(report["canary"]["metrics"]["error_fraction"], 0.2)
        self.assertEqual(report["canary"]["metrics"]["success_ms"]["p95"], 25)
        self.assertEqual(report["restored_health"], (digest(V1), True))
        self.assertEqual(report["recovery"]["metrics"], report["baseline"]["metrics"])
        self.assertEqual(report["retried"], 4)
        self.assertEqual(report["attempts"], 60)
        self.assertEqual(report["distinct_orders"], report["reconciled_bins"])
        self.assertEqual([e["passed"] for e in report["reinforced_ci"]], [True, False])


if __name__ == "__main__":
    if "--report" in sys.argv:
        print(json.dumps(trial(), indent=2))
    else:
        unittest.main(verbosity=2)
