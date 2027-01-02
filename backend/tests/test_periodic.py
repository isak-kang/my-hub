import asyncio

import pytest

from app.platform.scheduler.periodic import run_periodically

pytestmark = [pytest.mark.unit, pytest.mark.anyio]


async def test_runs_at_once_and_again_after_a_failure(caplog: pytest.LogCaptureFixture) -> None:
    runs = 0
    done = asyncio.Event()

    async def job() -> None:
        nonlocal runs
        runs += 1
        if runs == 1:
            raise RuntimeError("private detail")
        done.set()

    task = asyncio.create_task(run_periodically("job", job, 0))
    await asyncio.wait_for(done.wait(), 5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert runs >= 2
    assert "RuntimeError" in caplog.text and "private detail" not in caplog.text
