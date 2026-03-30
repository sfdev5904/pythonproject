"""Tests for file organization rules."""

from pathlib import Path

from dataflow.organizer.rules import ByDateCreated, ByExtension, ByFileSize, ByMimeType


class TestByExtension:
    def test_python_file(self, tmp_path: Path) -> None:
        f = tmp_path / "test.py"
        f.touch()
        assert ByExtension().categorize(f) == "code"

    def test_image_file(self, tmp_path: Path) -> None:
        f = tmp_path / "photo.jpg"
        f.touch()
        assert ByExtension().categorize(f) == "images"

    def test_document_file(self, tmp_path: Path) -> None:
        f = tmp_path / "report.pdf"
        f.touch()
        assert ByExtension().categorize(f) == "documents"

    def test_unknown_extension(self, tmp_path: Path) -> None:
        f = tmp_path / "file.xyz123"
        f.touch()
        assert ByExtension().categorize(f) is None

    def test_case_insensitive(self, tmp_path: Path) -> None:
        f = tmp_path / "IMAGE.JPG"
        f.touch()
        assert ByExtension().categorize(f) == "images"

    def test_custom_map(self, tmp_path: Path) -> None:
        f = tmp_path / "file.custom"
        f.touch()
        rule = ByExtension(custom_map={".custom": "my_category"})
        assert rule.categorize(f) == "my_category"

    def test_archive(self, tmp_path: Path) -> None:
        f = tmp_path / "backup.zip"
        f.touch()
        assert ByExtension().categorize(f) == "archives"

    def test_spreadsheet(self, tmp_path: Path) -> None:
        f = tmp_path / "data.csv"
        f.touch()
        assert ByExtension().categorize(f) == "spreadsheets"


class TestByMimeType:
    def test_text_file(self, tmp_path: Path) -> None:
        f = tmp_path / "readme.txt"
        f.touch()
        assert ByMimeType().categorize(f) == "documents"

    def test_image_file(self, tmp_path: Path) -> None:
        f = tmp_path / "icon.png"
        f.touch()
        assert ByMimeType().categorize(f) == "images"

    def test_unknown_file(self, tmp_path: Path) -> None:
        f = tmp_path / "mystery"
        f.touch()
        assert ByMimeType().categorize(f) is None


class TestByDateCreated:
    def test_returns_date_folder(self, tmp_path: Path) -> None:
        f = tmp_path / "test.txt"
        f.write_text("data")
        result = ByDateCreated().categorize(f)
        assert result is not None
        # Should be in YYYY/MM format
        parts = result.split("/")
        assert len(parts) == 2
        assert len(parts[0]) == 4  # Year
        assert len(parts[1]) == 2  # Month

    def test_priority(self) -> None:
        assert ByDateCreated().priority == 30


class TestByFileSize:
    def test_small_file(self, tmp_path: Path) -> None:
        f = tmp_path / "small.txt"
        f.write_bytes(b"x" * 100)
        assert ByFileSize().categorize(f) == "small_files"

    def test_medium_file(self, tmp_path: Path) -> None:
        f = tmp_path / "medium.bin"
        f.write_bytes(b"x" * (200 * 1024))
        assert ByFileSize().categorize(f) == "medium_files"

    def test_priority_order(self) -> None:
        assert ByExtension().priority < ByMimeType().priority
        assert ByMimeType().priority < ByDateCreated().priority
        assert ByDateCreated().priority < ByFileSize().priority
