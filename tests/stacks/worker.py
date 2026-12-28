"""A cancelled consumer must return the permit and preserve cancellation."""
import asyncio
from contextlib import asynccontextmanager


def verify(condition, name):
    if not condition:
        raise AssertionError("violation/" + name)
    print("ok/" + name)


@asynccontextmanager
async def lease(pool):
    await pool.acquire()
    try:
        yield
    finally:
        pool.release()


async def exercise():
    pool = asyncio.BoundedSemaphore(1)
    entered = asyncio.Event()
    waiting = asyncio.Event()

    async def run():
        try:
            async with lease(pool):
                entered.set()
                await waiting.wait()
        except asyncio.CancelledError:
            raise

    async with asyncio.timeout(5):
        task = asyncio.create_task(run())
        await entered.wait()
        verify(pool.locked(), "acquire")
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        verify(task.cancelled(), "propagate")
        verify(not pool.locked(), "release")
        async with lease(pool):
            if not pool.locked():
                raise AssertionError("permit was not reused")


asyncio.run(exercise())
