"""Fetch top stories from Hacker News (fully public Firebase API)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

import aiohttp

from dataflow.pipeline.base import DataSource

logger = logging.getLogger(__name__)

HN_BASE = "https://hacker-news.firebaseio.com/v0"


class HackerNewsSource(DataSource):
    """Fetches top stories from the Hacker News API with concurrent detail lookups."""

    def __init__(self, max_stories: int = 15) -> None:
        self.max_stories = max_stories

    @property
    def name(self) -> str:
        return "hackernews"

    async def _fetch_story(self, session: aiohttp.ClientSession, story_id: int) -> dict | None:
        try:
            async with session.get(f"{HN_BASE}/item/{story_id}.json") as resp:
                if resp.status == 200:
                    return await resp.json()
        except aiohttp.ClientError:
            pass
        return None

    async def fetch(self, session: aiohttp.ClientSession) -> list[dict]:
        try:
            async with session.get(f"{HN_BASE}/topstories.json") as resp:
                if resp.status != 200:
                    logger.warning("HN top stories returned %d", resp.status)
                    return []
                story_ids = await resp.json()
        except aiohttp.ClientError as e:
            logger.error("Failed to fetch HN top stories: %s", e)
            return []

        # Fetch story details concurrently
        top_ids = story_ids[: self.max_stories]
        tasks = [self._fetch_story(session, sid) for sid in top_ids]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]

    def transform(self, raw: list[dict]) -> list[dict]:
        """Normalize HN stories to a clean schema."""
        transformed = []
        for story in raw:
            transformed.append({
                "title": story.get("title", ""),
                "url": story.get("url", f"https://news.ycombinator.com/item?id={story.get('id')}"),
                "score": story.get("score", 0),
                "author": story.get("by", ""),
                "comments": story.get("descendants", 0),
                "time": datetime.fromtimestamp(
                    story.get("time", 0), tz=timezone.utc
                ).isoformat(),
                "_source": self.name,
            })
        return transformed
