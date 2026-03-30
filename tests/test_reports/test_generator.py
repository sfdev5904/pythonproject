"""Tests for the HTML report generator."""

from pathlib import Path

from dataflow.pipeline.pipeline import PipelineResult, SourceResult
from dataflow.reports.generator import ReportGenerator


class TestReportGenerator:
    def test_generates_html(self, tmp_path: Path, sample_pipeline_data: list[dict]) -> None:
        result = PipelineResult(
            sources=[
                SourceResult(source_name="hackernews", record_count=2, data=sample_pipeline_data[:2]),
                SourceResult(source_name="github_trending", record_count=1, data=sample_pipeline_data[2:3]),
                SourceResult(source_name="quotes", record_count=1, data=sample_pipeline_data[3:]),
            ],
            total_records=4,
            duration_seconds=1.5,
        )

        gen = ReportGenerator()
        output = tmp_path / "report.html"
        gen.generate(result, sample_pipeline_data, output)

        assert output.exists()
        content = output.read_text()
        assert "DataFlow Pipeline Report" in content
        assert "hackernews" in content
        assert "4" in content  # total records

    def test_handles_empty_data(self, tmp_path: Path) -> None:
        result = PipelineResult(
            sources=[],
            total_records=0,
            duration_seconds=0.1,
        )

        gen = ReportGenerator()
        output = tmp_path / "empty_report.html"
        gen.generate(result, [], output)

        assert output.exists()


class TestCharts:
    def test_bar_chart_returns_base64(self) -> None:
        from dataflow.reports.charts import create_bar_chart

        result = create_bar_chart(["A", "B", "C"], [10, 20, 30], "Test Chart")
        assert result.startswith("data:image/png;base64,")

    def test_pie_chart_returns_base64(self) -> None:
        from dataflow.reports.charts import create_pie_chart

        result = create_pie_chart(["X", "Y"], [60, 40], "Test Pie")
        assert result.startswith("data:image/png;base64,")

    def test_line_chart_returns_base64(self) -> None:
        from dataflow.reports.charts import create_line_chart

        result = create_line_chart([1, 2, 3], [10, 20, 15], "Test Line")
        assert result.startswith("data:image/png;base64,")
