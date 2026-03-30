"""Fetch trending repositories from GitHub (no API key required)."""

from __future__ import annotations

import logging

import aiohttp
from bs4 import BeautifulSoup

from dataflow.pipeline.base import DataSource

logger = logging.getLogger(__name__)

GITHUB_TRENDING_URL = "https://github.com/trending"


class GitHubTrendingSource(DataSource):
    """Scrapes GitHub's trending page for top repositories."""

    def __init__(self, language: str = "", since: str = "daily") -> None:
        self.language = language
        self.since = since

    @property
    def name(self) -> str:
        return "github_trending"

    async def fetch(self, session: aiohttp.ClientSession) -> list[dict]:
        params: dict[str, str] = {"since": self.since}
        if self.language:
            params["spoken_language_code"] = self.language

        url = GITHUB_TRENDING_URL
        if self.language:
            url = f"{GITHUB_TRENDING_URL}/{self.language}"

        try:
            async with session.get(url, params={"since": self.since}) as resp:
                if resp.status != 200:
                    logger.warning("GitHub trending returned %d", resp.status)
                    return []
                html = await resp.text()
        except aiohttp.ClientError as e:
            logger.error("Failed to fetch GitHub trending: %s", e)
            return []

        return self._parse_html(html)

    @staticmethod
    def _parse_html(html: str) -> list[dict]:
        """Parse trending page HTML into structured data."""
        soup = BeautifulSoup(html, "html.parser")
        repos: list[dict] = []

        for article in soup.select("article.Box-row"):
            # Repository name
            h2 = article.select_one("h2 a")
            if not h2:
                continue
            full_name = h2.get_text(strip=True).replace("\n", "").replace(" ", "")
            parts = full_name.split("/")
            author = parts[0] if len(parts) > 1 else ""
            repo_name = parts[1] if len(parts) > 1 else full_name

            # Description
            p = article.select_one("p")
            description = p.get_text(strip=True) if p else ""

            # Language
            lang_span = article.select_one("[itemprop='programmingLanguage']")
            language = lang_span.get_text(strip=True) if lang_span else "Unknown"

            # Stars
            stars_link = article.select("a.Link--muted")
            stars = ""
            forks = ""
            if len(stars_link) >= 1:
                stars = stars_link[0].get_text(strip=True).replace(",", "")
            if len(stars_link) >= 2:
                forks = stars_link[1].get_text(strip=True).replace(",", "")

            repos.append({
                "author": author,
                "repo": repo_name,
                "full_name": full_name,
                "description": description,
                "language": language,
                "stars": stars,
                "forks": forks,
                "url": f"https://github.com/{full_name}",
            })

        return repos

    def transform(self, raw: list[dict]) -> list[dict]:
        """Normalize star/fork counts to integers."""
        for item in raw:
            item["stars"] = int(item.get("stars") or 0)
            item["forks"] = int(item.get("forks") or 0)
            item["_source"] = self.name
        return raw
