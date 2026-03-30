"""Concrete file organization strategies."""

from __future__ import annotations

import mimetypes
from datetime import datetime
from pathlib import Path

from dataflow.organizer.base import OrganizationRule

EXTENSION_MAP: dict[str, str] = {
    # Code
    ".py": "code",
    ".js": "code",
    ".ts": "code",
    ".java": "code",
    ".cpp": "code",
    ".c": "code",
    ".h": "code",
    ".rs": "code",
    ".go": "code",
    ".rb": "code",
    ".php": "code",
    ".swift": "code",
    ".kt": "code",
    ".cs": "code",
    ".html": "code",
    ".css": "code",
    ".sql": "code",
    ".sh": "code",
    # Images
    ".jpg": "images",
    ".jpeg": "images",
    ".png": "images",
    ".gif": "images",
    ".bmp": "images",
    ".svg": "images",
    ".webp": "images",
    ".ico": "images",
    ".tiff": "images",
    # Documents
    ".pdf": "documents",
    ".doc": "documents",
    ".docx": "documents",
    ".txt": "documents",
    ".rtf": "documents",
    ".odt": "documents",
    ".md": "documents",
    ".tex": "documents",
    # Spreadsheets
    ".xls": "spreadsheets",
    ".xlsx": "spreadsheets",
    ".csv": "spreadsheets",
    ".ods": "spreadsheets",
    # Presentations
    ".ppt": "presentations",
    ".pptx": "presentations",
    ".odp": "presentations",
    # Audio
    ".mp3": "audio",
    ".wav": "audio",
    ".flac": "audio",
    ".aac": "audio",
    ".ogg": "audio",
    ".m4a": "audio",
    # Video
    ".mp4": "video",
    ".avi": "video",
    ".mkv": "video",
    ".mov": "video",
    ".wmv": "video",
    ".webm": "video",
    # Archives
    ".zip": "archives",
    ".tar": "archives",
    ".gz": "archives",
    ".rar": "archives",
    ".7z": "archives",
    ".bz2": "archives",
    # Data
    ".json": "data",
    ".xml": "data",
    ".yaml": "data",
    ".yml": "data",
    ".toml": "data",
    ".ini": "data",
    # Executables
    ".exe": "executables",
    ".msi": "executables",
    ".dmg": "executables",
    ".deb": "executables",
    ".rpm": "executables",
}


class ByExtension(OrganizationRule):
    """Categorize files by their extension using a predefined mapping."""

    def __init__(self, custom_map: dict[str, str] | None = None) -> None:
        self._map = {**EXTENSION_MAP, **(custom_map or {})}

    def categorize(self, path: Path) -> str | None:
        return self._map.get(path.suffix.lower())

    @property
    def priority(self) -> int:
        return 10

    @property
    def name(self) -> str:
        return "ByExtension"


class ByMimeType(OrganizationRule):
    """Fallback categorization using MIME type detection."""

    MIME_CATEGORY_MAP: dict[str, str] = {
        "text": "documents",
        "image": "images",
        "audio": "audio",
        "video": "video",
        "application/pdf": "documents",
        "application/zip": "archives",
        "application/json": "data",
        "application/xml": "data",
    }

    def categorize(self, path: Path) -> str | None:
        mime, _ = mimetypes.guess_type(str(path))
        if mime is None:
            return None
        if mime in self.MIME_CATEGORY_MAP:
            return self.MIME_CATEGORY_MAP[mime]
        major_type = mime.split("/")[0]
        return self.MIME_CATEGORY_MAP.get(major_type)

    @property
    def priority(self) -> int:
        return 20

    @property
    def name(self) -> str:
        return "ByMimeType"


class ByDateCreated(OrganizationRule):
    """Organize files into YYYY/MM/ folders based on modification time."""

    def categorize(self, path: Path) -> str | None:
        try:
            mtime = path.stat().st_mtime
            dt = datetime.fromtimestamp(mtime)
            return f"{dt.year}/{dt.month:02d}"
        except OSError:
            return None

    @property
    def priority(self) -> int:
        return 30

    @property
    def name(self) -> str:
        return "ByDateCreated"


class ByFileSize(OrganizationRule):
    """Categorize files by size into small/medium/large buckets."""

    SMALL_THRESHOLD = 100 * 1024  # 100 KB
    LARGE_THRESHOLD = 50 * 1024 * 1024  # 50 MB

    def categorize(self, path: Path) -> str | None:
        try:
            size = path.stat().st_size
        except OSError:
            return None
        if size < self.SMALL_THRESHOLD:
            return "small_files"
        if size > self.LARGE_THRESHOLD:
            return "large_files"
        return "medium_files"

    @property
    def priority(self) -> int:
        return 40

    @property
    def name(self) -> str:
        return "ByFileSize"
