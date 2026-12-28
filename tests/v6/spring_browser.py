"""Verify a generated Spring + Vue starter using local JARs and installed browsers."""
from pathlib import Path
import subprocess
import tempfile
import time

from playwright.sync_api import expect, sync_playwright

from lifecycle import TOOLS, prepare, run


def verify(engine, origin, channel, width, start):
    browser = engine.launch(channel=channel, headless=True)
    try:
        page = browser.new_page(viewport={"width": width, "height": 740}, service_workers="block")
        page.set_default_timeout(6000)
        errors, statuses = [], []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))

        def console(message):
            if message.type == "error" and message.location["url"] != origin + "/take?qty=10":
                errors.append("unexpected console error")

        def intercept(route):
            if not route.request.url.startswith(origin + "/"):
                errors.append("unexpected origin")
                return route.abort()
            return route.continue_()

        page.route("**/*", intercept)
        page.on("console", console)
        page.on("response", lambda r: statuses.append(r.status) if r.request.method == "POST" else None)
        page.goto(origin)
        label = page.get_by_role("heading")
        expect(label).to_have_text("可用库存 " + str(start))
        for qty, msg in [("10", "库存不足，请刷新余额"), ("3", "已出库")]:
            page.get_by_label("出库数量").fill(qty)
            page.get_by_role("button", name="确认出库").click()
            expect(page.get_by_role("status")).to_have_text(msg)
            expect(label).to_have_text("可用库存 " + str(start if qty == "10" else start - 3))
        page.reload()
        expect(label).to_have_text("可用库存 " + str(start - 3))
        if errors or statuses != [409, 200] or page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            raise RuntimeError(f"{channel} errors, unexpected status or overflow: {errors} {statuses}")
        print("PASS", channel, width, statuses, "retry, refresh and viewport")
    finally:
        browser.close()


def test_ui(folder):
    TOOLS["generate"]("spring-vue", folder)
    cmd, build = prepare("spring-vue", folder)
    run(folder, *build)
    log = folder / "server.log"
    with log.open("wb") as output:
        process = subprocess.Popen([*cmd, "--browser"], cwd=folder, stdin=subprocess.PIPE,
                                   stdout=output, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                ports = [line[5:] for line in log.read_text("utf8", errors="replace").splitlines()
                         if line.startswith("PORT ") and line[5:].isdigit()]
                if ports:
                    break
                if process.poll() is not None:
                    raise RuntimeError("Spring exited before opening the test port")
                time.sleep(0.25)
            else:
                raise TimeoutError("Spring startup timed out")
            with sync_playwright() as p:
                origin = "http://127.0.0.1:" + ports[0]
                verify(p.chromium, origin, "chrome", 360, 8)
                verify(p.chromium, origin, "msedge", 1200, 5)
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
        if process.returncode:
            raise RuntimeError("Spring shutdown failed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cw-ui-") as tmp:
        test_ui(Path(tmp) / "stockdesk")
