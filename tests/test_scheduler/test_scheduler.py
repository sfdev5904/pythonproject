"""Tests for the task scheduler."""

import asyncio

import pytest

from dataflow.scheduler.scheduler import TaskScheduler


class TestTaskScheduler:
    def test_add_task(self) -> None:
        scheduler = TaskScheduler()

        async def dummy() -> None:
            pass

        scheduler.add_task("test", dummy, 60)
        assert "test" in scheduler.tasks
        assert scheduler.tasks["test"].interval_seconds == 60

    def test_remove_task(self) -> None:
        scheduler = TaskScheduler()

        async def dummy() -> None:
            pass

        scheduler.add_task("test", dummy, 60)
        scheduler.remove_task("test")
        assert "test" not in scheduler.tasks

    @pytest.mark.asyncio
    async def test_task_executes(self) -> None:
        scheduler = TaskScheduler()
        counter = {"value": 0}

        async def increment() -> None:
            counter["value"] += 1

        scheduler.add_task("counter", increment, 0.1)
        scheduler._running = True

        # Run the task loop briefly
        task = asyncio.create_task(scheduler._run_loop(scheduler.tasks["counter"]))
        await asyncio.sleep(0.35)
        scheduler._running = False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

        assert counter["value"] >= 2

    def test_empty_scheduler(self) -> None:
        scheduler = TaskScheduler()
        assert len(scheduler.tasks) == 0
