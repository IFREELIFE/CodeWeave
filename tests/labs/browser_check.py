"""Offline Chrome + Vue + FastAPI + SQLite integration. Run in a copied lab."""
import argparse
from pathlib import Path
import runpy
import socket
import subprocess
import tempfile
from threading import Thread
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from playwright.sync_api import sync_playwright, expect
from pydantic import BaseModel, Field, StrictInt
import uvicorn

LAB = Path(__file__).resolve().parent
store = runpy.run_path(str(LAB / "store.py"))
HTML = """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>库存验收</title>
<style>form{display:grid;gap:12px;max-width:25rem;margin:2rem auto}
input,button{min-width:0;padding:12px;font-size:1rem}</style>
<main id="app"></main><script type="module" src="/app.js"></script></html>"""


class Command(BaseModel):
    key: str = Field(min_length=1, max_length=64)
    qty: StrictInt = Field(gt=0, le=2147483647)


def application(db, bundle):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/")
    def page():
        return HTMLResponse(HTML)

    @app.get("/app.js")
    def script():
        return Response(bundle, media_type="text/javascript")

    @app.get("/stock")
    def read():
        return {"left": store["snapshot"](db)[0]}

    @app.post("/take")
    def submit(item: Command):
        try:
            return {"left": store["take"](db, item.key, item.qty)}
        except ValueError as err:
            raise HTTPException(409, str(err)) from err

    return app


def verify(origin, db, channel):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel, headless=True)
        try:
            page = browser.new_page(service_workers="block", viewport={"width": 360, "height": 720})
            page.set_default_timeout(6000)
            errors, sent, statuses = [], [], []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def handle(route):
                request = route.request
                if not request.url.startswith(origin + "/"):
                    errors.append("unexpected origin")
                    return route.abort()
                if request.method == "POST" and request.url == origin + "/take":
                    sent.append(request.post_data_json)
                    upstream = route.fetch(max_redirects=0)
                    statuses.append(upstream.status)
                    # Lose the first success after a real commit. Retry through the same UI.
                    if len(sent) == 1:
                        return route.fulfill(status=503, body="unconfirmed")
                    return route.fulfill(response=upstream)
                return route.continue_()

            page.route("**/*", handle)
            page.goto(origin)
            assert not errors, errors
            value = page.get_by_role("status")
            qty = page.get_by_role("spinbutton", name="出库数量")
            submit = page.get_by_role("button", name="确认出库")
            error = page.get_by_role("alert")
            expect(value).to_have_text("5")
            for invalid in (True, "1", -1, 0, 2**31):
                rejected = page.request.post(origin + "/take", data={"qty": invalid, "key": "test"},
                                             max_redirects=0)
                assert rejected.status == 422
            assert store["snapshot"](db) == (5, 0)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.keyboard.press("Tab")
            expect(qty).to_be_focused()
            qty.fill("0")
            qty.press("Enter")
            assert qty.evaluate("el => !el.validity.valid") and not sent
            qty.fill("4")
            qty.press("Enter")
            expect(error).to_have_text("结果未确认，请重试原请求")
            assert store["snapshot"](db) == (1, 1)
            submit.click()
            expect(value).to_have_text("1")
            assert sent[0] == sent[1] and store["snapshot"](db) == (1, 1)
            conflict = page.request.post(origin + "/take", data={**sent[0], "qty": 1}, max_redirects=0)
            assert conflict.status == 409 and conflict.json()["detail"] == "conflict"
            assert store["snapshot"](db) == (1, 1)
            expect(qty).to_be_editable()
            qty.fill("2")
            submit.click()
            expect(error).to_have_text("库存不足")
            assert store["snapshot"](db) == (1, 1)
            expect(qty).to_be_editable()
            qty.fill("1")
            submit.click()
            expect(value).to_have_text("0")
            expect(error).to_have_text("")
            page.set_viewport_size({"width": 1280, "height": 800})
            page.reload()
            expect(value).to_have_text("0")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert statuses == [200, 200, 409, 200] and store["snapshot"](db) == (0, 2)
            assert not errors, errors
            print("PASS", channel, browser.version, "Vue -> HTTP", statuses, "SQLite balance=0 receipts=2")
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=["chrome", "msedge"], default="chrome")
    args = parser.parse_args()
    if not __debug__ or (LAB.parent.parent / "skills/manage-personal-skills").exists():
        parser.error("使用独立副本，开启断言")
    subprocess.run(["node", "node_modules/vue-tsc/bin/vue-tsc.js", "-p", "tsconfig.json"], cwd=LAB,
                   check=True, timeout=90)
    bundle = subprocess.check_output(["node", "bundle.mjs"], cwd=LAB, timeout=90)
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        db = Path(tmp) / "stock.db"
        store["initialize"](db)
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(application(db, bundle), ws="none", log_level="error"))
        worker = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(0.02)
            if not server.started:
                raise RuntimeError("loopback service failed to start")
            verify("http://127.0.0.1:" + str(sock.getsockname()[1]), db, args.channel)
        finally:
            server.should_exit = True
            worker.join(8)
            if worker.is_alive():
                raise RuntimeError("listener did not shut down")


if __name__ == "__main__":
    main()
