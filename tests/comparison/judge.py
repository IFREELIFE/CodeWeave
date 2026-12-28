"""Independent behavioral checks. Only run in reviewed submission copies."""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))


def process(*cmd, data=""):
    return subprocess.run(cmd, capture_output=True, input=data.encode(), timeout=20)


def node(body):
    program = "import assert from 'node:assert/strict';\n" + body + "\nconsole.log('verified')"
    result = process("node", "--unhandled-rejections=strict", "--input-type=module", "-e", program)
    if result.returncode or result.stdout.strip() != b"verified":
        raise AssertionError("Node check failed")


class create(unittest.TestCase):
    def test_cli(self):
        p = process(sys.executable, "-I", "-B", "catalog.py", data='\n{"id":"A","n":1}\n')
        self.assertEqual((p.returncode, json.loads(p.stdout)), (0, [{"id": "A", "n": 1}]))

    def test_stream(self):
        from catalog import build
        rows = [json.dumps(dict(id=k, n=n)) for k, n in [("z", 1), ("a", 2), ("z", -1)]]
        self.assertEqual(build(iter(rows)), [dict(id="z", n=0), dict(id="a", n=2)])

    def test_errors(self):
        from catalog import build
        for line in ['{"id":"","n":3}', '{"id":"k","n":true}', '{"id":"a","n":1.0}', '[]',
                     '{"id":"z","n":1,"n":2}']:
            with self.assertRaises(ValueError):
                build(iter([line]))
        p = process(sys.executable, "-I", "-B", "catalog.py", data='\n{"id":"a","n":1}\n???')
        self.assertEqual((p.returncode, p.stdout, p.stderr.strip()), (2, b"", b"bad line 3"))


class takeover(unittest.TestCase):
    def test_exact(self):
        from lookup import resolve
        rows = [("a", "k", 1), ("a", "k", None), ("A", "k", 9), ("", "k", 4)]
        self.assertIsNone(resolve(iter(rows), "a", "k", 12))

    def test_hierarchy(self):
        from lookup import resolve
        rows = [("prod", "A/B", 0), ("", "A/B", 9), ("production", "A/B", 1)]
        self.assertEqual(resolve(iter(rows), "prod/b/c", "A/B"), 0)
        self.assertEqual(resolve(iter(rows), "pro", "A/B"), 9)

    def test_identity(self):
        from lookup import resolve
        default = []
        self.assertIs(resolve(iter([]), "", "k", default), default)


class bug(unittest.TestCase):
    def check(self, body):
        node("import {wrap} from './once.mjs';" + body)

    def test_reentry(self):
        self.check("""
        let again,c=0; const f=wrap(k=>{if(++c===1)again=f(k);return 7});
        const p=f('');assert.equal(c,1);assert.equal(p,again);assert.equal(await p,7);
        assert.notEqual(f(''),p);assert.equal(c,2)""")

    def test_reject(self):
        self.check("""
        let c=0;const f=wrap(()=>{if(++c===1)throw Error('x');return {then(ok){ok(2)}}});
        const p=f('x');await assert.rejects(p,/x/);assert.equal(await f('x'),2);
        await new Promise(r=>setImmediate(r))""")

    def test_keys(self):
        self.check("""
        const a={}, b={}, f=wrap(k=>Promise.resolve(k));
        const p=f(a);assert.equal(f(a),p);assert.notEqual(p,f(b));assert.equal(await p,a)""")


class refactor(unittest.TestCase):
    def test_rounding(self):
        import api
        import rates
        self.assertEqual((rates.percent(True), rates.percent(False)), (5, 10))
        for x, vip, value in [(5, False, 1), (-10, True, -1), (10**100+4, False, 10**99)]:
            self.assertEqual(api.fee(x, vip=vip), value)
        self.assertEqual(api.totals(iter([(5, False), (5, False)])), 2)

    def test_api(self):
        import api
        for value in (True, 1.5, "10"):
            with self.assertRaises(TypeError):
                api.fee(value)
        with self.assertRaises(TypeError):
            api.fee(1, True)

    def test_delegation(self):
        import api
        from unittest.mock import patch
        with patch("rates.charge", return_value=7):
            self.assertEqual(api.fee(2), 7)
        with patch("api.fee", return_value=8):
            self.assertEqual(api.totals(iter([(1, True)])), 8)


class contract(unittest.TestCase):
    def test_versions(self):
        import wire
        data = wire.encode(2**64 - 1, False)
        self.assertEqual(json.loads(data), {"id": str(2**64-1), "ok": False})
        node("import {decode} from './peer.mjs';" +
             "assert.deepEqual(decode(" + json.dumps(data) + "),{id:'18446744073709551615',ok:false});" +
             """assert.deepEqual(decode('{"id":0}'),{id:"0",ok:true});
             assert.deepEqual(decode('{"id":"0","ok":false,"z":1}'),{id:"0",ok:false})""")

    def test_encode(self):
        import wire
        for args in ((-1, True), (2**64, False), (False, True), (1, 0)):
            with self.assertRaises(ValueError):
                wire.encode(*args)

    def test_decode(self):
        node(r"""import {decode} from './peer.mjs';
        for(const id of ["01","+1","1\n"," 1","18446744073709551616",null,[],true,-1,9007199254740992])
          assert.throws(()=>decode(JSON.stringify({id,ok:true})),TypeError);
        for(const t of ['bad','null','{"id":"1"}','{"id":1,"ok":null}'])
          assert.throws(()=>decode(t),TypeError)""")


class concurrency(unittest.TestCase):
    def test_replay(self):
        from pool import Pool
        p = Pool(7)
        self.assertEqual([p.take("a", 2), p.take("b", 5), p.take("a", 2)], [5, 0, 5])
        with self.assertRaises(KeyError):
            p.take("a", 1)
        with self.assertRaises(AttributeError):
            p.balance = 4

    def test_invalid(self):
        from pool import Pool
        p = Pool(2)
        for x in [0, -1, True, 1.5]:
            with self.assertRaises(ValueError):
                p.take("k", x)
        with self.assertRaises(BufferError):
            p.take("k", 3)
        self.assertEqual(p.take("k", 2), 0)

    def test_race(self):
        from pool import Pool
        from threading import Barrier
        p = Pool(2)
        gate = Barrier(12)
        def run(i):
            gate.wait(timeout=5)
            return p.take(str(i % 2), 1)
        with concurrent.futures.ThreadPoolExecutor(12) as workers:
            values = list(workers.map(run, range(12)))
        self.assertEqual(sorted(values), [0]*6 + [1]*6)
        self.assertEqual(p.balance, 0)


class gui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).with_name("events.rs").read_bytes()
        Path("events.rs").write_bytes(source)
        p = process("rustc", "--edition=2021", "--test", "events.rs", "-o", "events.exe")
        if p.returncode:
            raise AssertionError("failed to compile reducer")

    def check(self, case):
        p = process(str(Path("events.exe").resolve()), "--exact", case)
        self.assertEqual(p.returncode, 0)
        self.assertIn(b"1 passed; 0 failed", p.stdout)

    def test_progress(self):
        self.check("progress")

    def test_cancel(self):
        self.check("cancel")

    def test_finish(self):
        self.check("finish")


class resume(unittest.TestCase):
    def test_gap(self):
        from sync import resume
        out = []
        rows = [(5,"e"), (3,"c"), (1,"z"), (2,"b"), (2,"b"), (1,"y")]
        self.assertEqual(resume(1, iter(rows), lambda *x: out.append(x)), 3)
        self.assertEqual(out, [(2,"b"), (3,"c")])

    def test_conflict(self):
        from sync import resume
        out = []
        with self.assertRaises(ValueError):
            resume(0, iter([(1,""), (4,""), (4,"b")]), lambda *x: out.append(x))
        self.assertEqual(out, [])

    def test_restart(self):
        from sync import resume
        out, events = [], [(2,"b"), (1,"a")]
        def write(n, payload):
            if n == 2:
                raise TimeoutError()
            out.append(n)
        with self.assertRaises(TimeoutError):
            resume(0, iter(events), write)
        self.assertEqual(out, [1])
        self.assertEqual(resume(1, iter(events), lambda n, v: out.append(n)), 2)
        self.assertEqual(out, [1, 2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
