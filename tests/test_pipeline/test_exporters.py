"""Tests for data exporters."""

import csv
import json
from pathlib import Path

from dataflow.pipeline.exporters import export_csv, export_json


class TestExportJson:
    def test_export_creates_file(self, tmp_path: Path) -> None:
        data = [{"key": "value", "num": 42}]
        output = tmp_path / "test.json"
        export_json(data, output)

        assert output.exists()
        loaded = json.loads(output.read_text())
        assert len(loaded) == 1
        assert loaded[0]["key"] == "value"

    def test_export_nested_data(self, tmp_path: Path) -> None:
        data = [{"nested": {"a": 1}, "list": [1, 2, 3]}]
        output = tmp_path / "nested.json"
        export_json(data, output)

        loaded = json.loads(output.read_text())
        assert loaded[0]["nested"]["a"] == 1

    def test_creates_parent_dirs(self, tmp_path: Path) -> None:
        output = tmp_path / "deep" / "nested" / "file.json"
        export_json([{"x": 1}], output)
        assert output.exists()


class TestExportCsv:
    def test_export_creates_file(self, tmp_path: Path) -> None:
        data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
        output = tmp_path / "test.csv"
        export_csv(data, output)

        assert output.exists()
        with open(output) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 2
        assert rows[0]["name"] == "Alice"

    def test_handles_nested_data(self, tmp_path: Path) -> None:
        data = [{"name": "Test", "meta": {"x": 1}, "tags": ["a", "b"]}]
        output = tmp_path / "nested.csv"
        export_csv(data, output)
        assert output.exists()

    def test_empty_data(self, tmp_path: Path) -> None:
        output = tmp_path / "empty.csv"
        export_csv([], output)
        # Should not crash


class TestExportTransformer:
    def test_transform_pipeline(self) -> None:
        from dataflow.pipeline.transformer import TransformPipeline

        data = [{"text": "Hello&amp;World", "name": "  spaces  everywhere  "}]
        pipeline = TransformPipeline()
        result = pipeline.run(data)

        assert result[0]["text"] == "Hello&World"
        assert result[0]["name"] == "spaces everywhere"
        assert "_fetched_at" in result[0]
        assert "_index" in result[0]
