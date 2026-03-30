"""Core engine that applies organization rules and moves files."""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from pathlib import Path

from dataflow.organizer.base import OrganizationRule

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OrganizeResult:
    """Outcome of organizing a single file."""

    source: Path
    destination: Path | None
    rule_used: str
    was_duplicate: bool = False
    skipped: bool = False
    error: str | None = None


@dataclass
class OrganizerEngine:
    """Applies organization rules to files and manages moves."""

    target_root: Path
    rules: list[OrganizationRule] = field(default_factory=list)
    dry_run: bool = False

    def __post_init__(self) -> None:
        self.rules.sort(key=lambda r: r.priority)

    @staticmethod
    def _file_hash(path: Path, chunk_size: int = 8192) -> str:
        """Compute SHA-256 hash of a file for duplicate detection."""
        sha256 = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(chunk_size):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _resolve_destination(self, path: Path, category: str) -> Path:
        """Determine final destination, handling name collisions."""
        dest_dir = self.target_root / category
        dest = dest_dir / path.name

        if not dest.exists():
            return dest

        # Same content → duplicate
        if self._file_hash(path) == self._file_hash(dest):
            return dest  # will be flagged as duplicate

        # Different content → find unique name
        stem = path.stem
        suffix = path.suffix
        counter = 1
        while dest.exists():
            dest = dest_dir / f"{stem}_{counter}{suffix}"
            counter += 1
        return dest

    def organize_file(self, path: Path) -> OrganizeResult:
        """Categorize and move a single file."""
        if not path.is_file():
            return OrganizeResult(
                source=path, destination=None, rule_used="none", skipped=True, error="Not a file"
            )

        for rule in self.rules:
            category = rule.categorize(path)
            if category is not None:
                dest = self._resolve_destination(path, category)
                dest_dir = dest.parent

                # Check for duplicate
                if dest.exists() and self._file_hash(path) == self._file_hash(dest):
                    logger.info("Duplicate skipped: %s", path.name)
                    return OrganizeResult(
                        source=path, destination=dest, rule_used=rule.name, was_duplicate=True
                    )

                if not self.dry_run:
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    path.rename(dest)
                    logger.info("Moved: %s → %s", path.name, dest)
                else:
                    logger.info("Would move: %s → %s", path.name, dest)

                return OrganizeResult(source=path, destination=dest, rule_used=rule.name)

        logger.debug("No rule matched: %s", path.name)
        return OrganizeResult(
            source=path, destination=None, rule_used="none", skipped=True, error="No matching rule"
        )

    def organize_directory(self, source: Path) -> list[OrganizeResult]:
        """Organize all files in a directory (non-recursive by default)."""
        results: list[OrganizeResult] = []
        for item in sorted(source.iterdir()):
            if item.is_file() and not item.name.startswith("."):
                results.append(self.organize_file(item))
        return results
