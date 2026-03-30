"""Asyncio-based task scheduler for recurring automation jobs."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Awaitable, Callable

from rich.console import Console
from rich.live import Live
from rich.table import Table

logger = logging.getLogger(__name__)
console = Console()


@dataclass
class ScheduledTask:
    """A task registered with the scheduler."""

    name: str
    coro_factory: Callable[[], Awaitable]
    interval_seconds: float
    last_run: datetime | None = None
    run_count: int = 0
    last_error: str | None = None
    _task: asyncio.Task | None = field(default=None, repr=False)


class TaskScheduler:
    """Simple asyncio-based interval scheduler."""

    def __init__(self) -> None:
        self.tasks: dict[str, ScheduledTask] = {}
        self._running = False

    def add_task(
        self,
        name: str,
        coro_factory: Callable[[], Awaitable],
        interval_seconds: float,
    ) -> None:
        """Register a recurring task."""
        self.tasks[name] = ScheduledTask(
            name=name,
            coro_factory=coro_factory,
            interval_seconds=interval_seconds,
        )
        logger.info("Registered task: %s (every %.0fs)", name, interval_seconds)

    def remove_task(self, name: str) -> None:
        """Unregister a task."""
        task = self.tasks.pop(name, None)
        if task and task._task:
            task._task.cancel()

    async def _run_loop(self, scheduled: ScheduledTask) -> None:
        """Run a single task on its interval."""
        while self._running:
            try:
                await scheduled.coro_factory()
                scheduled.last_run = datetime.now(tz=timezone.utc)
                scheduled.run_count += 1
                scheduled.last_error = None
                logger.info("Task '%s' completed (run #%d)", scheduled.name, scheduled.run_count)
            except Exception as e:
                scheduled.last_error = str(e)
                logger.error("Task '%s' failed: %s", scheduled.name, e)
            await asyncio.sleep(scheduled.interval_seconds)

    def _build_status_table(self) -> Table:
        """Build a Rich table showing scheduler status."""
        table = Table(title="DataFlow Scheduler", show_lines=True)
        table.add_column("Task", style="cyan", min_width=20)
        table.add_column("Interval", justify="right")
        table.add_column("Runs", justify="right", style="green")
        table.add_column("Last Run", min_width=20)
        table.add_column("Status")

        for t in self.tasks.values():
            interval = f"{t.interval_seconds:.0f}s"
            last_run = t.last_run.strftime("%H:%M:%S") if t.last_run else "—"
            status = (
                f"[red]Error: {t.last_error}[/red]"
                if t.last_error
                else "[green]OK[/green]" if t.last_run else "[dim]Pending[/dim]"
            )
            table.add_row(t.name, interval, str(t.run_count), last_run, status)

        return table

    async def start(self, show_dashboard: bool = True) -> None:
        """Start all scheduled tasks. Blocks until Ctrl+C."""
        if not self.tasks:
            console.print("[yellow]No tasks registered.[/yellow]")
            return

        self._running = True
        console.print(f"\n[bold cyan]Scheduler started[/bold cyan] with {len(self.tasks)} task(s)")
        console.print("[dim]Press Ctrl+C to stop[/dim]\n")

        # Launch all task loops
        for scheduled in self.tasks.values():
            scheduled._task = asyncio.create_task(self._run_loop(scheduled))

        try:
            if show_dashboard:
                with Live(self._build_status_table(), console=console, refresh_per_second=1) as live:
                    while self._running:
                        live.update(self._build_status_table())
                        await asyncio.sleep(1)
            else:
                while self._running:
                    await asyncio.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Stop all scheduled tasks."""
        self._running = False
        for scheduled in self.tasks.values():
            if scheduled._task:
                scheduled._task.cancel()
        console.print("\n[yellow]Scheduler stopped.[/yellow]")
