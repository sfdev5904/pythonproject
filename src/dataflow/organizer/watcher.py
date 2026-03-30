"""Directory watcher using watchdog for real-time file organization."""

from __future__ import annotations

import logging
import time

from rich.console import Console
from rich.live import Live
from rich.spinner import Spinner
from watchdog.events import FileCreatedEvent, FileSystemEventHandler
from watchdog.observers import Observer

from dataflow.organizer.engine import OrganizerEngine

logger = logging.getLogger(__name__)
console = Console()


class _OrganizerHandler(FileSystemEventHandler):
    """Watchdog handler that auto-organizes newly created files."""

    def __init__(self, engine: OrganizerEngine) -> None:
        self.engine = engine
        self.processed = 0

    def on_created(self, event: FileCreatedEvent) -> None:  # type: ignore[override]
        if event.is_directory:
            return
        from pathlib import Path

        path = Path(event.src_path)
        # Small delay to let file writes complete
        time.sleep(0.5)
        if path.exists():
            result = self.engine.organize_file(path)
            if not result.skipped:
                self.processed += 1
                console.print(
                    f"  [green]✓[/green] Organized: {result.source.name} → "
                    f"[cyan]{result.destination}[/cyan] ({result.rule_used})"
                )


def watch_directory(engine: OrganizerEngine, watch_path: str) -> None:
    """Watch a directory and auto-organize new files. Blocks until Ctrl+C."""
    from pathlib import Path

    path = Path(watch_path)
    if not path.is_dir():
        console.print(f"[red]Error:[/red] {watch_path} is not a valid directory")
        return

    handler = _OrganizerHandler(engine)
    observer = Observer()
    observer.schedule(handler, str(path), recursive=False)
    observer.start()

    console.print(f"\n[bold cyan]👁  Watching:[/bold cyan] {path}")
    console.print("[dim]Drop files into this directory to auto-organize them. Ctrl+C to stop.[/dim]\n")

    try:
        with Live(Spinner("dots", text="Watching for new files..."), refresh_per_second=4):
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        console.print(f"\n[yellow]Stopped.[/yellow] Organized {handler.processed} files.")
    observer.join()
