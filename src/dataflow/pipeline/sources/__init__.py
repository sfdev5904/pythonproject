"""Built-in data sources for the pipeline."""

from dataflow.pipeline.sources.github_trending import GitHubTrendingSource
from dataflow.pipeline.sources.hackernews import HackerNewsSource
from dataflow.pipeline.sources.quotes import QuotesSource
from dataflow.pipeline.sources.weather import WeatherSource

__all__ = ["GitHubTrendingSource", "HackerNewsSource", "QuotesSource", "WeatherSource"]
