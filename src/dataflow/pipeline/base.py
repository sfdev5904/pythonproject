"""Abstract base class for async data sources."""

from __future__ import annotations

from abc import ABC, abstractmethod

import aiohttp


class DataSource(ABC):
    """Interface for an async data source that can fetch and transform data."""

    @abstractmethod
    async def fetch(self, session: aiohttp.ClientSession) -> list[dict]:
        """Fetch raw data from the source. Must handle errors gracefully."""

    @abstractmethod
    def transform(self, raw: list[dict]) -> list[dict]:
        """Clean and normalize raw data into a consistent schema."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable source identifier."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
