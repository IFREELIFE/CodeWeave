"""Exercise the three v5 local integrations in a reviewed, disposable labs copy."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import runpy
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from urllib import parse, request, error

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from playwright.sync_api import sync_playwright, expect
from pydantic import StrictInt
import uvicorn

HERE = Path(__file__).resolve().parent
revision = runpy.run_path(str(HERE / "accept-labs.py"))["revision"]
mysql = runpy.run_path(str(HERE / "mysql-lab.py"))["verify"]


@contextmanager
def serve(app):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, ws="none", log_level="error", timeout_graceful_shutdown=4))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(0.02)
            if not server.started:
                raise RuntimeError("local API not ready")
            yield sock.getsockname()[1]
        finally:
            server.should_exit = True
            thread.join(6)
            if thread.is_alive() or server.server_state.connections or server.server_state.tasks:
                raise RuntimeError("incomplete shutdown")


def browser_bundle(lab, *args):
    return subprocess.check_output(["node", "bundle.mjs", *args], cwd=lab, timeout=90)


def orders(lab, work, java, binary):
    jars = runpy.run_path(str(lab / "spring_check.py"))["classpath"]()
    cp = os.pathsep.join([str(work), *jars])
    subprocess.run([java / "javac", "-proc:none", "--release", "21", "-cp", cp, "-d", work,
                    lab / "Fulfillment.java"], cwd=work, check=True, timeout=60)
    (work / "bundle.js").write_bytes(browser_bundle(lab, "--dispatch"))
    token = secrets.token_hex(24)

    def exercise(sql, client, env):
        sql("CREATE TABLE units(id INT PRIMARY KEY,n INT NOT NULL CHECK(n>=0)) ENGINE=InnoDB;"
            "INSERT INTO units VALUES(1,5);CREATE TABLE audit(k VARBINARY(48) PRIMARY KEY,"
            "qty INT NOT NULL,remaining INT NOT NULL) ENGINE=InnoDB;")
        args = [java / "java", "-cp", cp, "sample.Fulfillment", *client]
        proc = subprocess.Popen(args, cwd=work, env=dict(env, LAB_TOKEN=token), stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(600):
                if proc.poll() is not None:
                    raise RuntimeError("Spring startup failed")
                if (work / "port").is_file():
                    break
                time.sleep(0.05)
            port = int((work / "port").read_text())
            origin = f"http://127.0.0.1:{port}"

            def post(key, qty=1, auth=token):
                data = parse.urlencode(dict(key=key, qty=qty)).encode()
                req = request.Request(origin + "/order", data, headers={"X-Lab": auth})
                try:
                    with request.build_opener(request.ProxyHandler({})).open(req, timeout=10) as resp:
                        return resp.status, resp.read()
                except error.HTTPError as err:
                    with err:
                        err.read()
                        return err.code, b""

            assert post("bad", 1, "no")[0] == 403 and post("bad", 0)[0] == 400
            with sync_playwright() as p:
                browser = p.chromium.launch(channel="chrome", headless=True)
                try:
                    page = browser.new_page(service_workers="block")
                    sent = []

                    def route(r):
                        if not r.request.url.startswith(origin + "/"):
                            return r.abort()
                        if r.request.url == origin + "/order":
                            sent.append(r.request.post_data)
                            res = r.fetch(headers={**r.request.headers, "X-Lab": token}, max_redirects=0)
                            assert res.status == 200, res.status
                            if len(sent) == 1:
                                return r.fulfill(status=503, body="lost")
                            return r.fulfill(response=res)
                        return r.continue_()

                    page.route("**/*", route)
                    page.goto(origin, timeout=10000)
                    page.get_by_role("button", name="Dispatch").click(timeout=6000)
                    expect(page.get_by_role("status")).to_have_text("Unconfirmed")
                    assert sql("SELECT n,(SELECT COUNT(*) FROM audit) FROM units;") == "1\t1"
                    page.reload(timeout=10000)
                    expect(page.get_by_role("spinbutton")).to_have_value("4")
                    expect(page.get_by_role("spinbutton")).not_to_be_editable()
                    page.get_by_role("button", name="Retry").click(timeout=6000)
                    expect(page.get_by_role("status")).to_have_text("Receipt balance 1")
                    assert len(sent) == 2 and sent[0] == sent[1]
                    assert page.evaluate("sessionStorage.getItem('dispatch.pending.v1')") is None
                    page.evaluate("sessionStorage.setItem('dispatch.pending.v1', 'broken')")
                    page.reload(timeout=10000)
                    expect(page.get_by_role("button")).to_be_disabled()
                    expect(page.get_by_role("status")).to_have_text("Check pending receipt")
                    assert len(sent) == 2
                finally:
                    browser.close()
            assert post(parse.parse_qs(sent[0])["key"][0], 1)[0] == 409
            with ThreadPoolExecutor(2) as pool:
                assert sorted(r[0] for r in pool.map(post, ["last-A", "last-B"])) == [200, 409]
            assert sql("SELECT n,(SELECT COUNT(*) FROM audit) FROM units;") == "0\t2"
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            if proc.returncode:
                raise RuntimeError("Spring did not stop normally")

    with tempfile.TemporaryDirectory() as tmp:
        version = mysql(binary, Path(tmp).resolve(), exercise)
    print("PASS Vue + Spring + private MySQL", version, "denial, reload, retry, conflict, race and audit")


def sync(lab, work, java, kt):
    helper = runpy.run_path(str(lab / "browser_check.py"))
    store = helper["store"]
    path = work / "sync.db"
    store["initialize"](path)
    app = helper["application"](path, browser_bundle(lab))
    missed = False

    @app.middleware("http")
    async def lose_response(req, handler):
        nonlocal missed
        response = await handler(req)
        if req.url.path == "/take" and not missed and response.status_code == 200:
            missed = True
            return Response(status_code=503)
        return response

    subprocess.run([java / "java", f"-Dkotlin.home={kt}", "-cp", kt / "lib/*",
                    "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", lab/"Sync.kt", "-d", work / "sync.jar"],
                   cwd=work, timeout=100, check=True)
    cp = os.pathsep.join([str(work / "sync.jar"), str(kt / "lib/kotlin-stdlib.jar")])

    def client(*args):
        return subprocess.check_output([java / "java", "-cp", cp, "SyncKt", *args], cwd=work, timeout=15).strip()

    assert client("enqueue", "3") == b"pending"
    record = work / "pending"
    original = record.read_bytes()
    with serve(app) as port:
        assert client("sync", str(port)) == b"pending"
        assert record.read_bytes() == original and store["snapshot"](path) == (2, 1)
        assert client("sync", str(port)) == b"committed" and not record.exists()
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(service_workers="block")
                origin = f"http://127.0.0.1:{port}"
                page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin + "/") else r.abort())
                page.goto(origin, timeout=10000)
                expect(page.get_by_role("status")).to_have_text("2")
                page.get_by_role("spinbutton").fill("2", timeout=5000)
                page.get_by_role("button").click(timeout=5000)
                expect(page.get_by_role("status")).to_have_text("0")
            finally:
                browser.close()
        assert client("enqueue", "1") == b"pending"
        pending = record.read_bytes()
        assert client("sync", str(port)) == b"needs review"
        assert pending == record.read_bytes() and store["snapshot"](path) == (0, 2)
    print("PASS Kotlin JVM restart + FastAPI + SQLite + Vue, lost reply, replay and retained conflict")


def jobs(lab, work):
    subprocess.run(["cargo", "build", "--locked", "--offline", "--target-dir", work, "--bin", "batches"],
                   cwd=lab, check=True, timeout=150)
    exe = work / "debug/batches.exe"
    app = FastAPI()
    slots = asyncio.Semaphore(2)
    saturated = threading.Event()

    @app.post("/tasks")
    async def submit(batch: list[list[StrictInt]]):
        if not 1 <= len(batch) <= 64 or any(
                len(r) != 2 or not 0 <= r[0] <= 2**32 - 1 or not 0 <= r[1] <= 1000 for r in batch):
            raise HTTPException(400, "size or range")
        if slots.locked():
            raise HTTPException(429, "overloaded")
        async with slots:
            if slots.locked():
                saturated.set()
            p = await asyncio.create_subprocess_exec(exe, *(f"{n}:{ms}" for n, ms in batch),
                                                     stdout=asyncio.subprocess.PIPE, cwd=work)
            try:
                raw, _ = await asyncio.wait_for(p.communicate(), timeout=4)
            except TimeoutError:
                raise HTTPException(504, "deadline") from None
            finally:
                if p.returncode is None:
                    p.kill()
                    await p.wait()
            if p.returncode:
                raise HTTPException(502, "worker")
            data = [list(map(int, line.split(b":"))) for line in raw.splitlines()]
            if any(len(row) != 2 for row in data) or sorted(r[0] for r in data) != list(range(len(batch))):
                raise HTTPException(502, "incomplete")
            return [str(n) for _, n in sorted(data)]

    with serve(app) as port:
        def post(values):
            req = request.Request(f"http://127.0.0.1:{port}/tasks", json.dumps(values).encode(),
                                  headers={"Content-Type": "application/json"})
            try:
                with request.build_opener(request.ProxyHandler({})).open(req, timeout=7) as res:
                    return json.load(res)
            except error.HTTPError as err:
                with err:
                    err.read()
                    return err.code
        for bad in (True, 1.0, "2", None):
            assert post([[bad, 0]]) == 422
        assert post([[2, 1]] * 65) == 400 and post([[2, 1001]]) == 400
        with ThreadPoolExecutor(2) as pool:
            slow = [pool.submit(post, [[2, 1000]] * 12) for _ in range(2)]
            assert saturated.wait(timeout=2), "requests never overlapped"
            assert post([[2, 0]]) == 429
            assert [task.result(timeout=8) for task in slow] == [504, 504]
        assert post([[2**32 - 1, 50], [2, 0], [3, 0], [0, 0]]) == [str((2**32 - 1)**2), "4", "9", "0"]
        with ThreadPoolExecutor(2) as pool:
            loads = [[[n, 0] for n in range(64)] for _ in range(2)]
            assert list(pool.map(post, loads)) == [[str(n * n) for n in range(64)]] * 2
    print("PASS FastAPI + Tokio, bounded batch, overload, timeout, recovery, ordering and u64 precision")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("project", choices=["orders", "jobs", "sync", "all"])
    parser.add_argument("--java-home", type=Path)
    parser.add_argument("--kotlin-home", type=Path)
    parser.add_argument("--mysql-bin", type=Path)
    args = parser.parse_args()
    if not __debug__ or os.name != "nt":
        parser.error("Windows integration lab requires assertions")
    lab = args.lab.resolve(strict=True)
    start = revision(lab)
    for name in ("orders", "jobs", "sync"):
        if args.project not in {name, "all"}:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            if name == "jobs":
                jobs(lab, work)
            else:
                if not args.java_home or not (args.kotlin_home if name == "sync" else args.mysql_bin):
                    parser.error("supply JDK plus Kotlin home (sync) or MySQL bin (orders)")
                java = args.java_home.resolve(strict=True) / "bin"
                if name == "sync":
                    sync(lab, work, java, args.kotlin_home.resolve(strict=True))
                else:
                    orders(lab, work, java, args.mysql_bin.resolve(strict=True))
        if revision(lab) != start:
            raise ValueError("lab changed")
    print("PASS", args.project, start)


if __name__ == "__main__":
    main()
