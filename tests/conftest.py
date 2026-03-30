"""Shared test fixtures for DataFlow Automator."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def sample_files(tmp_path: Path) -> Path:
    """Create a directory with sample files for organizer tests."""
    files = {
        "report.pdf": b"fake pdf",
        "photo.jpg": b"fake jpeg",
        "script.py": b"print('test')",
        "notes.txt": b"some notes",
        "data.csv": b"a,b\n1,2",
        "song.mp3": b"audio bytes",
        "archive.zip": b"PK data",
        "config.yaml": b"key: value",
    }
    for name, content in files.items():
        (tmp_path / name).write_bytes(content)
    return tmp_path


@pytest.fixture
def target_dir(tmp_path: Path) -> Path:
    """Create a clean target directory for organized files."""
    target = tmp_path / "organized"
    target.mkdir()
    return target


@pytest.fixture
def sample_pipeline_data() -> list[dict]:
    """Pre-built pipeline output for testing reports and exporters."""
    return [
        {
            "title": "Test Story 1",
            "url": "https://example.com/1",
            "score": 150,
            "author": "user1",
            "_source": "hackernews",
        },
        {
            "title": "Test Story 2",
            "url": "https://example.com/2",
            "score": 300,
            "author": "user2",
            "_source": "hackernews",
        },
        {
            "repo": "test-repo",
            "author": "testuser",
            "full_name": "testuser/test-repo",
            "stars": 1000,
            "forks": 50,
            "language": "Python",
            "_source": "github_trending",
        },
        {
            "quote": "The only way to do great work is to love what you do.",
            "author": "Steve Jobs",
            "_source": "quotes",
        },
    ]
