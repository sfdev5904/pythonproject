"""Pipeline orchestrator — fetches, transforms, and exports data from multiple sources."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import aiohttp
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

from dataflow.pipeline.base import DataSource
from dataflow.pipeline.exporters import export_csv, export_json
from dataflow.pipeline.transformer import TransformPipeline

logger = logging.getLogger(__name__)
console = Console()


@dataclass(frozen=True)
class SourceResult:
    """Result from a single data source fetch."""

    source_name: str
    record_count: int
    data: list[dict]
    error: str | None = None


@dataclass(frozen=True)
class PipelineResult:
    """Aggregate result from a full pipeline run."""

    sources: list[SourceResult]
    total_records: int
    duration_seconds: float
    output_files: list[Path] = field(default_factory=list)


class DataPipeline:
    """Orchestrates async data collection from multiple sources."""

    def __init__(
        self,
        sources: list[DataSource],
        transformer: TransformPipeline | None = None,
        timeout: int = 30,
    ) -> None:
        self.sources = sources
        self.transformer = transformer or TransformPipeline()
        self.timeout = timeout

    async def _fetch_source(
        self,
        source: DataSource,
        session: aiohttp.ClientSession,
        progress: Progress,
        task_id: int,
    ) -> SourceResult:
        """Fetch and transform data from a single source."""
        progress.update(task_id, description=f"[cyan]Fetching {source.name}...")
        try:
            raw = await asyncio.wait_for(source.fetch(session), timeout=self.timeout)
            transformed = source.transform(raw)
            progress.update(
                task_id, description=f"[green]✓ {source.name} ({len(transformed)} records)"
            )
            return SourceResult(
                source_name=source.name,
                record_count=len(transformed),
                data=transformed,
            )
        except TimeoutError:
            progress.update(task_id, description=f"[red]✗ {source.name} (timeout)")
            return SourceResult(source_name=source.name, record_count=0, data=[], error="timeout")
        except Exception as e:
            progress.update(task_id, description=f"[red]✗ {source.name} ({e})")
            return SourceResult(source_name=source.name, record_count=0, data=[], error=str(e))

    async def run(self, output_dir: Path | None = None) -> PipelineResult:
        """Execute the full pipeline: fetch → transform → export."""
        start = datetime.now(tz=timezone.utc)
        all_data: list[dict] = []
        source_results: list[SourceResult] = []
        output_files: list[Path] = []

        console.print("\n[bold cyan]🚀 DataFlow Pipeline[/bold cyan]")
        console.print(f"[dim]Sources: {', '.join(s.name for s in self.sources)}[/dim]\n")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task_ids = {
                source: progress.add_task(f"[dim]Waiting: {source.name}...", total=None)
                for source in self.sources
            }

            async with aiohttp.ClientSession() as session:
                coros = [
                    self._fetch_source(source, session, progress, task_ids[source])
                    for source in self.sources
                ]
                results = await asyncio.gather(*coros)

        for result in results:
            source_results.append(result)
            if result.data:
                all_data.extend(result.data)

        # Apply global transforms
        all_data = self.transformer.run(all_data)

        # Export if output directory specified
        if output_dir:
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            json_path = export_json(all_data, output_dir / f"pipeline_{timestamp}.json")
            csv_path = export_csv(all_data, output_dir / f"pipeline_{timestamp}.csv")
            output_files = [json_path, csv_path]

            # Also export per-source files
            for result in source_results:
                if result.data:
                    export_json(
                        result.data,
                        output_dir / f"{result.source_name}_{timestamp}.json",
                    )

        elapsed = (datetime.now(tz=timezone.utc) - start).total_seconds()

        # Summary
        console.print(f"\n[bold green]Pipeline complete![/bold green]")
        console.print(f"  Records collected: [cyan]{len(all_data)}[/cyan]")
        console.print(f"  Duration: [cyan]{elapsed:.2f}s[/cyan]")
        if output_files:
            console.print(f"  Output: [cyan]{output_dir}[/cyan]")

        return PipelineResult(
            sources=source_results,
            total_records=len(all_data),
            duration_seconds=elapsed,
            output_files=output_files,
        )
