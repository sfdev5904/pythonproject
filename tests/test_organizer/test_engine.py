"""Tests for the organizer engine."""

from pathlib import Path

from dataflow.organizer.engine import OrganizerEngine
from dataflow.organizer.rules import ByExtension


class TestOrganizerEngine:
    def test_organize_single_file(self, tmp_path: Path) -> None:
        source = tmp_path / "source"
        target = tmp_path / "target"
        source.mkdir()

        f = source / "test.py"
        f.write_text("print('hello')")

        engine = OrganizerEngine(target_root=target, rules=[ByExtension()])
        result = engine.organize_file(f)

        assert not result.skipped
        assert result.rule_used == "ByExtension"
        assert result.destination == target / "code" / "test.py"
        assert (target / "code" / "test.py").exists()

    def test_organize_directory(self, sample_files: Path, target_dir: Path) -> None:
        engine = OrganizerEngine(target_root=target_dir, rules=[ByExtension()])
        results = engine.organize_directory(sample_files)

        assert len(results) > 0
        moved = [r for r in results if not r.skipped]
        assert len(moved) > 0
        assert (target_dir / "code").exists()
        assert (target_dir / "documents").exists()

    def test_dry_run(self, tmp_path: Path) -> None:
        source = tmp_path / "source"
        target = tmp_path / "target"
        source.mkdir()

        f = source / "test.py"
        f.write_text("code")

        engine = OrganizerEngine(target_root=target, rules=[ByExtension()], dry_run=True)
        result = engine.organize_file(f)

        assert not result.skipped
        assert f.exists()  # File should NOT have been moved
        assert not (target / "code" / "test.py").exists()

    def test_duplicate_detection(self, tmp_path: Path) -> None:
        source = tmp_path / "source"
        target = tmp_path / "target" / "code"
        source.mkdir()
        target.mkdir(parents=True)

        content = b"same content"
        src_file = source / "test.py"
        src_file.write_bytes(content)
        (target / "test.py").write_bytes(content)  # Same file already there

        engine = OrganizerEngine(target_root=tmp_path / "target", rules=[ByExtension()])
        result = engine.organize_file(src_file)

        assert result.was_duplicate

    def test_name_collision_different_content(self, tmp_path: Path) -> None:
        source = tmp_path / "source"
        target = tmp_path / "target" / "code"
        source.mkdir()
        target.mkdir(parents=True)

        (source / "test.py").write_bytes(b"new content")
        (target / "test.py").write_bytes(b"old content")

        engine = OrganizerEngine(target_root=tmp_path / "target", rules=[ByExtension()])
        result = engine.organize_file(source / "test.py")

        assert not result.was_duplicate
        assert result.destination == target / "test_1.py"

    def test_skip_non_file(self, tmp_path: Path) -> None:
        engine = OrganizerEngine(target_root=tmp_path, rules=[ByExtension()])
        result = engine.organize_file(tmp_path)  # Directory, not file
        assert result.skipped

    def test_no_matching_rule(self, tmp_path: Path) -> None:
        source = tmp_path / "mystery_file"
        source.write_text("???")

        engine = OrganizerEngine(target_root=tmp_path / "target", rules=[ByExtension()])
        result = engine.organize_file(source)
        assert result.skipped
