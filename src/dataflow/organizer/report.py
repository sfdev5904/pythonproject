"""Organization summary report generation."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from rich.console import Console
from rich.table import Table

from dataflow.organizer.engine import OrganizeResult

console = Console()


def print_report(results: list[OrganizeResult]) -> None:
    """Print a rich summary table of organization results."""
    if not results:
        console.print("[yellow]No files were processed.[/yellow]")
        return

    table = Table(title="Organization Report", show_lines=True)
    table.add_column("File", style="cyan", min_width=20)
    table.add_column("Destination", style="green", min_width=25)
    table.add_column("Rule", style="magenta")
    table.add_column("Status", justify="center")

    moved = 0
    duplicates = 0
    skipped = 0

    for r in results:
        if r.was_duplicate:
            status = "[yellow]duplicate[/yellow]"
            duplicates += 1
        elif r.skipped:
            status = "[red]skipped[/red]"
            skipped += 1
        else:
            status = "[green]moved[/green]"
            moved += 1

        table.add_row(
            r.source.name,
            str(r.destination or "—"),
            r.rule_used,
            status,
        )

    console.print(table)
    console.print(
        f"\n[bold]Summary:[/bold] {moved} moved, {duplicates} duplicates, {skipped} skipped"
    )


def save_report_json(results: list[OrganizeResult], output: Path) -> None:
    """Save organization results as a JSON report."""
    data = {
        "total_files": len(results),
        "moved": sum(1 for r in results if not r.skipped and not r.was_duplicate),
        "duplicates": sum(1 for r in results if r.was_duplicate),
        "skipped": sum(1 for r in results if r.skipped),
        "categories": dict(Counter(
            str(r.destination.parent.name) for r in results if r.destination and not r.skipped
        )),
        "files": [
            {
                "source": str(r.source),
                "destination": str(r.destination) if r.destination else None,
                "rule": r.rule_used,
                "duplicate": r.was_duplicate,
                "skipped": r.skipped,
            }
            for r in results
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2))
    console.print(f"\n[dim]Report saved to {output}[/dim]")
