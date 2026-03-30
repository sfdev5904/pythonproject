"""Fetch inspirational quotes from ZenQuotes API (no key required)."""

from __future__ import annotations

import logging

import aiohttp

from dataflow.pipeline.base import DataSource

logger = logging.getLogger(__name__)


class QuotesSource(DataSource):
    """Fetches random quotes from the ZenQuotes API."""

    def __init__(self, count: int = 5) -> None:
        self.count = count

    @property
    def name(self) -> str:
        return "quotes"

    async def fetch(self, session: aiohttp.ClientSession) -> list[dict]:
        url = "https://zenquotes.io/api/quotes"
        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    logger.warning("ZenQuotes returned %d", resp.status)
                    return []
                data = await resp.json(content_type=None)
                return data[: self.count] if isinstance(data, list) else []
        except (aiohttp.ClientError, ValueError) as e:
            logger.error("Failed to fetch quotes: %s", e)
            return []

    def transform(self, raw: list[dict]) -> list[dict]:
        """Normalize quote data."""
        return [
            {
                "quote": item.get("q", ""),
                "author": item.get("a", "Unknown"),
                "_source": self.name,
            }
            for item in raw
            if item.get("q")
        ]
