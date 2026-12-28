"""Offline TypeScript compiler integration. Only use a trusted local compiler."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

tool = Path(__file__).resolve().parents[2] / "skills/change-impact-analysis/scripts/calls.mjs"
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("compiler", type=Path)
args = p.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    (root / "a.ts").write_text("export function send() {}")
    (root / "b.ts").write_text("export {send as put} from './a'")
    (root / "c.ts").write_text("import {put as hit} from './b'\nimport * as api from './a'\n"
                               "hit()\napi.send()\nfunction demo(){function hit(){} hit()}")
    cmd = ["node", tool, args.compiler.resolve(strict=True), root, "a.ts", "send", "c.ts"]
    ok = subprocess.run([*cmd, "b.ts"], capture_output=True, timeout=30, check=True)
    data = json.loads(ok.stdout)
    if data["calls"] != [["c.ts", 3, 1], ["c.ts", 4, 1]] or data["gaps"]:
        raise AssertionError(data)
    gap = subprocess.run(cmd, capture_output=True, timeout=30)
    if gap.returncode != 1 or not json.loads(gap.stdout)["gaps"]:
        raise AssertionError("missing reference")
    print("PASS re-export, alias, namespace, shadow, missing source")
