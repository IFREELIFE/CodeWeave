"""Isolated FastAPI inventory test. Only binds an ephemeral loopback port."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import socket
import threading
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StrictInt
import uvicorn


class Claim(BaseModel):
    qty: StrictInt


def create_app():
    app = FastAPI()
    balance = 5
    lock = asyncio.Lock()

    @app.get("/stock")
    async def read():
        return {"left": balance}

    @app.post("/stock/take")
    async def take(claim: Claim):
        nonlocal balance
        if claim.qty <= 0:
            raise HTTPException(400, "invalid")
        async with lock:
            if balance < claim.qty:
                raise HTTPException(409, "underflow")
            balance -= claim.qty
            return {"left": balance}

    return app


def exercise():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        config = uvicorn.Config(create_app(), log_level="error", ws="none")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.02)
            if not server.started:
                raise RuntimeError("server unavailable")
            port = listener.getsockname()[1]

            def request(qty=None):
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
                try:
                    if qty is None:
                        conn.request("GET", "/stock")
                    else:
                        conn.request("POST", "/stock/take", json.dumps(dict(qty=qty)),
                                     {"Content-Type": "application/json"})
                    response = conn.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    conn.close()

            assert request() == (200, {"left": 5})
            assert request(True)[0] == 422 and request(0)[0] == 400
            with ThreadPoolExecutor(2) as pool:
                results = sorted(pool.map(request, [4, 4]))
            assert results == [(200, {"left": 1}), (409, {"detail": "underflow"})]
            assert request() == (200, {"left": 1})
            print(json.dumps(results[0][1]))
        finally:
            server.should_exit = True
            thread.join(5)
            if thread.is_alive():
                raise TimeoutError("server did not stop")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("tests require assertions")
    exercise()
