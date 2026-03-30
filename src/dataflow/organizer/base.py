"""Abstract base class for file organization strategies."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class OrganizationRule(ABC):
    """Strategy interface for categorizing files into target folders.

    Rules are evaluated by priority (lower = higher priority).
    The first rule that returns a non-None category wins.
    """

    @abstractmethod
    def categorize(self, path: Path) -> str | None:
        """Return a target subfolder name for the file, or None to skip."""

    @property
    @abstractmethod
    def priority(self) -> int:
        """Lower values are evaluated first."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable rule name."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(priority={self.priority})"
