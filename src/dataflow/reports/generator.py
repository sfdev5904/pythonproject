"""HTML report generator using Jinja2 templates and matplotlib charts."""

from __future__ import annotations

import logging
import webbrowser
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from rich.console import Console

from dataflow.pipeline.pipeline import PipelineResult
from dataflow.reports.charts import create_bar_chart, create_pie_chart

logger = logging.getLogger(__name__)
console = Console()

TEMPLATES_DIR = Path(__file__).parent / "templates"


class ReportGenerator:
    """Builds HTML reports from pipeline results with embedded charts."""

    def __init__(self, template_name: str = "report.html") -> None:
        self.env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=True,
        )
        self.template_name = template_name

    def _build_charts(self, data_by_source: dict[str, list[dict]]) -> list[str]:
        """Generate charts from the collected data."""
        charts: list[str] = []

        # Records per source (pie chart)
        source_names = list(data_by_source.keys())
        source_counts = [len(v) for v in data_by_source.values()]
        if source_names:
            charts.append(create_pie_chart(source_names, source_counts, "Records by Source"))

        # GitHub trending: top repos by stars
        github_data = data_by_source.get("github_trending", [])
        if github_data:
            sorted_repos = sorted(github_data, key=lambda x: x.get("stars", 0), reverse=True)[:10]
            names = [r.get("full_name", r.get("repo", ""))[:25] for r in sorted_repos]
            stars = [r.get("stars", 0) for r in sorted_repos]
            if any(stars):
                charts.append(create_bar_chart(names, stars, "Top Trending Repos by Stars", ylabel="Stars"))

        # HackerNews: top stories by score
        hn_data = data_by_source.get("hackernews", [])
        if hn_data:
            sorted_stories = sorted(hn_data, key=lambda x: x.get("score", 0), reverse=True)[:10]
            titles = [s.get("title", "")[:30] for s in sorted_stories]
            scores = [s.get("score", 0) for s in sorted_stories]
            if any(scores):
                charts.append(
                    create_bar_chart(titles, scores, "Top HN Stories by Score", "#a6e3a1", "Score")
                )

        return charts

    def generate(
        self,
        result: PipelineResult,
        all_data: list[dict],
        output: Path,
        open_browser: bool = False,
    ) -> Path:
        """Generate an HTML report and write it to disk."""
        # Group data by source
        data_by_source: dict[str, list[dict]] = defaultdict(list)
        for item in all_data:
            source = item.get("_source", "unknown")
            data_by_source[source].append(item)

        # Build charts
        charts = self._build_charts(dict(data_by_source))

        # Calculate metrics
        successful = sum(1 for s in result.sources if not s.error)
        success_rate = round(successful / len(result.sources) * 100) if result.sources else 0

        # Render template
        template = self.env.get_template(self.template_name)
        html_content = template.render(
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_records=result.total_records,
            source_count=len(result.sources),
            duration=f"{result.duration_seconds:.2f}",
            success_rate=success_rate,
            sources=[
                {"name": s.source_name, "record_count": s.record_count, "error": s.error}
                for s in result.sources
            ],
            charts=charts,
            data_by_source=dict(data_by_source),
        )

        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(html_content, encoding="utf-8")
        console.print(f"\n[bold green]Report generated:[/bold green] {output}")

        if open_browser:
            webbrowser.open(output.as_uri())

        return output
