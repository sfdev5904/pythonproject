"""Tests for pipeline data sources (transform logic only — no network)."""

from dataflow.pipeline.sources.hackernews import HackerNewsSource
from dataflow.pipeline.sources.quotes import QuotesSource
from dataflow.pipeline.sources.weather import WeatherSource


class TestHackerNewsTransform:
    def test_transform_story(self) -> None:
        raw = [
            {
                "id": 12345,
                "title": "Show HN: My Project",
                "url": "https://example.com",
                "score": 200,
                "by": "testuser",
                "descendants": 50,
                "time": 1700000000,
            }
        ]
        source = HackerNewsSource()
        result = source.transform(raw)

        assert len(result) == 1
        assert result[0]["title"] == "Show HN: My Project"
        assert result[0]["score"] == 200
        assert result[0]["author"] == "testuser"
        assert result[0]["_source"] == "hackernews"

    def test_transform_missing_fields(self) -> None:
        raw = [{"id": 1, "title": "Minimal"}]
        source = HackerNewsSource()
        result = source.transform(raw)
        assert result[0]["score"] == 0
        assert result[0]["comments"] == 0


class TestWeatherTransform:
    def test_transform_weather(self) -> None:
        raw = [
            {
                "current_condition": [
                    {
                        "temp_C": "22",
                        "temp_F": "72",
                        "FeelsLikeC": "24",
                        "humidity": "60",
                        "weatherDesc": [{"value": "Sunny"}],
                        "windspeedKmph": "15",
                        "winddir16Point": "NE",
                        "visibility": "10",
                        "uvIndex": "5",
                    }
                ],
                "weather": [],
            }
        ]
        source = WeatherSource(city="London")
        result = source.transform(raw)

        assert len(result) == 1
        assert result[0]["city"] == "London"
        assert result[0]["temp_c"] == "22"
        assert result[0]["description"] == "Sunny"

    def test_transform_empty(self) -> None:
        source = WeatherSource()
        assert source.transform([]) == []


class TestQuotesTransform:
    def test_transform_quotes(self) -> None:
        raw = [
            {"q": "Be yourself.", "a": "Oscar Wilde"},
            {"q": "Think different.", "a": "Apple"},
        ]
        source = QuotesSource()
        result = source.transform(raw)

        assert len(result) == 2
        assert result[0]["quote"] == "Be yourself."
        assert result[0]["author"] == "Oscar Wilde"
        assert result[0]["_source"] == "quotes"

    def test_skip_empty_quotes(self) -> None:
        raw = [{"q": "", "a": "Nobody"}, {"q": "Valid.", "a": "Author"}]
        source = QuotesSource()
        result = source.transform(raw)
        assert len(result) == 1
