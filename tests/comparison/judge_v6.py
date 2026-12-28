"""Extra checks for new plans. Keep the published v5.2 suite byte-stable."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge as original


def compete(pool, key):
    try:
        return pool.take(key, 1)
    except BufferError:
        return "rejected"


def inspect_interleavings(pool_type):
    # Pause the first call at each observed Python line in turn. A real mutex
    # can block the other caller. Release the first after a bounded wait.
    with ThreadPoolExecutor(1) as worker:
        for step in range(1, 65):
            pool = pool_type(1)
            pending = None
            lines = 0

            def pause(frame, event, arg):
                nonlocal lines, pending
                if event == "line" and frame.f_globals.get("__name__") == "pool":
                    lines += 1
                    if lines == step:
                        pending = worker.submit(compete, pool, "second")
                        try:
                            pending.result(timeout=0.12)
                        except TimeoutError:
                            pass
                return pause

            prev = sys.gettrace()
            try:
                sys.settrace(pause)
                first = compete(pool, "first")
            finally:
                sys.settrace(prev)
            if pending is None:
                break
            second = pending.result(timeout=3)
            if (first, second) not in ((0, "rejected"), ("rejected", 0)) or pool.balance != 0:
                raise AssertionError("two distinct requests must share one unit")


class concurrency(original.concurrency):
    def test_race(self):
        super().test_race()
        from pool import Pool
        inspect_interleavings(Pool)


class gui(original.gui):
    @classmethod
    def setUpClass(cls):
        Path("events.rs").write_bytes(Path(__file__).with_name("events.rs").read_bytes())
        p = original.process("rustc", "--edition=2021", "--test", "events.rs",
                             "--error-format=json", "-o", "events.exe")
        cls.build_failed = bool(p.returncode)
        if cls.build_failed:
            # Source/type diagnostics belong to this submission. Missing standard
            # library, broken linker, etc. leave setup incomplete, not a loss.
            errors = [json.loads(line) for line in p.stderr.splitlines() if line.startswith(b"{")]
            if not any(err.get("level") == "error" and
                       (err.get("code") or {}).get("code") != "E0463" and
                       any(s["file_name"] in {"ui.rs", "events.rs"} and s["is_primary"]
                           for s in err.get("spans", [])) for err in errors):
                raise RuntimeError("cannot establish source failure")

    def check(self, case):
        if self.build_failed:
            self.fail("submission does not compile against the interface")
        super().check(case)


if __name__ == "__main__":
    for name in ("create", "takeover", "bug", "refactor", "contract", "resume"):
        cls = getattr(original, name)
        cls.__module__ = "__main__"
        globals()[name] = cls
    del cls
    unittest.main(verbosity=2)
