"""Typer CLI application — the main entry point for DataFlow Automator."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console

from dataflow import __version__
from dataflow.config import Settings
from dataflow.logging_config import setup_logging

app = typer.Typer(
    name="dataflow",
    help="DataFlow Automator — Smart file organization, async data pipelines, "
    "real-time system monitoring, and automated reporting.",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold cyan]DataFlow Automator[/bold cyan] v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Enable debug logging")
    ] = False,
    version: Annotated[
        Optional[bool],
        typer.Option("--version", "-V", callback=_version_callback, is_eager=True, help="Show version"),
    ] = None,
) -> None:
    """DataFlow Automator — your all-in-one Python automation toolkit."""
    setup_logging("DEBUG" if verbose else "INFO")


# ─── Organize Command ───────────────────────────────────────────────────────

@app.command()
def organize(
    source: Annotated[
        Path,
        typer.Argument(help="Directory to organize"),
    ] = Path("."),
    target: Annotated[
        Path,
        typer.Option("--target", "-t", help="Target directory for organized files"),
    ] = Path("organized"),
    rules: Annotated[
        str,
        typer.Option("--rules", "-r", help="Comma-separated rules: extension,mime,date,size"),
    ] = "extension",
    watch: Annotated[
        bool,
        typer.Option("--watch", "-w", help="Watch directory for new files"),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", "-n", help="Preview changes without moving files"),
    ] = False,
) -> None:
    """[bold cyan]Organize[/bold cyan] files using smart categorization rules.

    Supports extension-based, MIME type, date, and file size strategies.
    """
    from dataflow.organizer import ByDateCreated, ByExtension, ByFileSize, ByMimeType
    from dataflow.organizer.engine import OrganizerEngine
    from dataflow.organizer.report import print_report
    from dataflow.organizer.watcher import watch_directory

    rule_map = {
        "extension": ByExtension,
        "mime": ByMimeType,
        "date": ByDateCreated,
        "size": ByFileSize,
    }

    active_rules = []
    for r in rules.split(","):
        r = r.strip().lower()
        if r in rule_map:
            active_rules.append(rule_map[r]())
        else:
            console.print(f"[yellow]Unknown rule: {r}[/yellow]")

    if not active_rules:
        active_rules = [ByExtension()]

    engine = OrganizerEngine(
        target_root=target.resolve(),
        rules=active_rules,
        dry_run=dry_run,
    )

    if watch:
        watch_directory(engine, str(source.resolve()))
    else:
        source_path = source.resolve()
        if not source_path.is_dir():
            console.print(f"[red]Error:[/red] {source_path} is not a directory")
            raise typer.Exit(1)

        console.print(f"\n[bold cyan]Organizing files in:[/bold cyan] {source_path}")
        if dry_run:
            console.print("[yellow](dry run — no files will be moved)[/yellow]")
        console.print(f"[dim]Rules: {', '.join(r.name for r in active_rules)}[/dim]\n")

        results = engine.organize_directory(source_path)
        print_report(results)


# ─── Pipeline Command ────────────────────────────────────────────────────────

@app.command()
def pipeline(
    sources: Annotated[
        str,
        typer.Option("--sources", "-s", help="Comma-separated sources: github,hn,weather,quotes"),
    ] = "github,hn,weather,quotes",
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output directory for exported data"),
    ] = Path("output"),
    report: Annotated[
        bool,
        typer.Option("--report", "-r", help="Generate HTML report after pipeline run"),
    ] = False,
    open_report: Annotated[
        bool,
        typer.Option("--open", help="Open report in browser"),
    ] = False,
    city: Annotated[
        str,
        typer.Option("--city", "-c", help="City for weather data"),
    ] = "New York",
) -> None:
    """[bold cyan]Run[/bold cyan] the async data pipeline to fetch from multiple sources.

    Collects data from GitHub Trending, Hacker News, weather APIs, and more.
    """
    from dataflow.pipeline.pipeline import DataPipeline
    from dataflow.pipeline.sources import (
        GitHubTrendingSource,
        HackerNewsSource,
        QuotesSource,
        WeatherSource,
    )

    source_map = {
        "github": GitHubTrendingSource,
        "hn": lambda: HackerNewsSource(max_stories=15),
        "weather": lambda: WeatherSource(city=city),
        "quotes": lambda: QuotesSource(count=5),
    }

    active_sources = []
    for s in sources.split(","):
        s = s.strip().lower()
        if s in source_map:
            factory = source_map[s]
            active_sources.append(factory() if callable(factory) else factory)
        else:
            console.print(f"[yellow]Unknown source: {s}[/yellow]")

    if not active_sources:
        console.print("[red]No valid sources specified.[/red]")
        raise typer.Exit(1)

    dp = DataPipeline(sources=active_sources)
    output_dir = output.resolve()
    result = asyncio.run(dp.run(output_dir=output_dir))

    if report:
        from dataflow.reports.generator import ReportGenerator

        # Collect all data for report
        all_data = []
        for sr in result.sources:
            all_data.extend(sr.data)

        gen = ReportGenerator()
        report_path = output_dir / "report.html"
        gen.generate(result, all_data, report_path, open_browser=open_report)


# ─── Monitor Command ─────────────────────────────────────────────────────────

@app.command()
def monitor(
    interval: Annotated[
        float,
        typer.Option("--interval", "-i", help="Refresh interval in seconds"),
    ] = 1.0,
    alerts: Annotated[
        bool,
        typer.Option("--alerts/--no-alerts", help="Enable threshold alerts"),
    ] = True,
) -> None:
    """[bold cyan]Launch[/bold cyan] the real-time system monitoring dashboard.

    Shows CPU, memory, disk, and network stats with live updates.
    """
    from dataflow.monitor.dashboard import run_dashboard

    asyncio.run(run_dashboard(interval=interval, enable_alerts=alerts))


# ─── Report Command ──────────────────────────────────────────────────────────

@app.command()
def report(
    input_dir: Annotated[
        Path,
        typer.Argument(help="Directory containing pipeline output JSON files"),
    ] = Path("output"),
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output HTML file path"),
    ] = Path("output/report.html"),
    open_browser: Annotated[
        bool,
        typer.Option("--open", help="Open report in browser"),
    ] = False,
) -> None:
    """[bold cyan]Generate[/bold cyan] an HTML report from existing pipeline data."""
    import json

    from dataflow.pipeline.pipeline import PipelineResult, SourceResult
    from dataflow.reports.generator import ReportGenerator

    input_path = input_dir.resolve()
    if not input_path.is_dir():
        console.print(f"[red]Error:[/red] {input_path} is not a directory")
        raise typer.Exit(1)

    # Load all JSON files from the output directory
    all_data: list[dict] = []
    source_results: list[SourceResult] = []

    for json_file in sorted(input_path.glob("*.json")):
        if json_file.name.startswith("pipeline_"):
            try:
                data = json.loads(json_file.read_text())
                if isinstance(data, list):
                    all_data.extend(data)
            except json.JSONDecodeError:
                console.print(f"[yellow]Skipping invalid JSON: {json_file.name}[/yellow]")

    if not all_data:
        console.print("[yellow]No pipeline data found. Run `dataflow pipeline` first.[/yellow]")
        raise typer.Exit(1)

    # Build source results from data
    sources_seen: dict[str, list[dict]] = {}
    for item in all_data:
        src = item.get("_source", "unknown")
        sources_seen.setdefault(src, []).append(item)

    for name, records in sources_seen.items():
        source_results.append(SourceResult(source_name=name, record_count=len(records), data=records))

    result = PipelineResult(
        sources=source_results,
        total_records=len(all_data),
        duration_seconds=0,
    )

    gen = ReportGenerator()
    gen.generate(result, all_data, output.resolve(), open_browser=open_browser)


# ─── Schedule Command ────────────────────────────────────────────────────────

@app.command()
def schedule(
    task: Annotated[
        str,
        typer.Option("--task", "-t", help="Task to schedule: pipeline, monitor"),
    ] = "pipeline",
    every: Annotated[
        int,
        typer.Option("--every", "-e", help="Interval in seconds"),
    ] = 300,
    city: Annotated[
        str,
        typer.Option("--city", "-c", help="City for weather data"),
    ] = "New York",
) -> None:
    """[bold cyan]Schedule[/bold cyan] recurring automation tasks.

    Run data pipelines or monitoring on an interval.
    """
    from dataflow.pipeline.pipeline import DataPipeline
    from dataflow.pipeline.sources import (
        GitHubTrendingSource,
        HackerNewsSource,
        QuotesSource,
        WeatherSource,
    )
    from dataflow.scheduler.scheduler import TaskScheduler

    settings = Settings.from_env()
    settings.ensure_dirs()
    scheduler = TaskScheduler()

    if task == "pipeline":
        dp = DataPipeline(
            sources=[
                GitHubTrendingSource(),
                HackerNewsSource(),
                WeatherSource(city=city),
                QuotesSource(),
            ]
        )

        async def run_pipeline() -> None:
            await dp.run(output_dir=settings.output_dir)

        scheduler.add_task("pipeline", run_pipeline, every)
    else:
        console.print(f"[red]Unknown task: {task}[/red]")
        raise typer.Exit(1)

    asyncio.run(scheduler.start())


# ─── Demo Command ────────────────────────────────────────────────────────────

@app.command()
def demo() -> None:
    """[bold cyan]Run[/bold cyan] a curated demo showcasing all DataFlow features."""
    import tempfile

    console.print("\n[bold cyan]" + "=" * 60)
    console.print("   DataFlow Automator — Feature Demo")
    console.print("=" * 60 + "[/bold cyan]\n")

    # 1. File Organizer Demo
    console.print("[bold magenta]━━━ 1/3: Smart File Organizer ━━━[/bold magenta]\n")

    with tempfile.TemporaryDirectory() as tmpdir:
        source_dir = Path(tmpdir) / "messy_folder"
        target_dir = Path(tmpdir) / "organized"
        source_dir.mkdir()

        # Create sample files
        sample_files = {
            "report.pdf": b"PDF content",
            "photo.jpg": b"JPEG data",
            "script.py": b"print('hello')",
            "notes.txt": b"Important notes",
            "data.csv": b"col1,col2\n1,2",
            "song.mp3": b"audio data",
            "archive.zip": b"PK compressed",
            "config.yaml": b"key: value",
            "presentation.pptx": b"slides",
            "video.mp4": b"video data",
        }

        for name, content in sample_files.items():
            (source_dir / name).write_bytes(content)

        console.print(f"[dim]Created {len(sample_files)} sample files in temp directory[/dim]\n")

        from dataflow.organizer import ByExtension, OrganizerEngine
        from dataflow.organizer.report import print_report

        engine = OrganizerEngine(target_root=target_dir, rules=[ByExtension()])
        results = engine.organize_directory(source_dir)
        print_report(results)

    # 2. Pipeline Demo
    console.print("\n[bold magenta]━━━ 2/3: Async Data Pipeline ━━━[/bold magenta]")

    from dataflow.pipeline.pipeline import DataPipeline
    from dataflow.pipeline.sources import (
        GitHubTrendingSource,
        HackerNewsSource,
        QuotesSource,
        WeatherSource,
    )

    dp = DataPipeline(
        sources=[
            GitHubTrendingSource(),
            HackerNewsSource(max_stories=5),
            WeatherSource(city="New York"),
            QuotesSource(count=3),
        ]
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = asyncio.run(dp.run(output_dir=output_dir))

        # Generate report
        if result.total_records > 0:
            console.print("\n[bold magenta]━━━ 3/3: Automated Report ━━━[/bold magenta]")
            from dataflow.reports.generator import ReportGenerator

            all_data = []
            for sr in result.sources:
                all_data.extend(sr.data)

            gen = ReportGenerator()
            report_path = output_dir / "demo_report.html"
            gen.generate(result, all_data, report_path, open_browser=True)

    console.print("\n[bold cyan]" + "=" * 60)
    console.print("   Demo complete! Try these commands:")
    console.print("=" * 60 + "[/bold cyan]")
    console.print("  [green]dataflow organize ./my-folder --rules extension,date[/green]")
    console.print("  [green]dataflow pipeline --sources github,hn --report --open[/green]")
    console.print("  [green]dataflow monitor --interval 0.5[/green]")
    console.print("  [green]dataflow schedule --task pipeline --every 600[/green]")
    console.print()
