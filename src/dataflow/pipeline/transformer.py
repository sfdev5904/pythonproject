"""Data transformation utilities for pipeline output."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from typing import Callable


def clean_html_entities(data: list[dict]) -> list[dict]:
    """Unescape HTML entities in all string fields."""
    for item in data:
        for key, value in item.items():
            if isinstance(value, str):
                item[key] = html.unescape(value)
    return data


def normalize_whitespace(data: list[dict]) -> list[dict]:
    """Collapse multiple whitespace characters into single spaces."""
    for item in data:
        for key, value in item.items():
            if isinstance(value, str):
                item[key] = re.sub(r"\s+", " ", value).strip()
    return data


def add_metadata(data: list[dict]) -> list[dict]:
    """Add fetch timestamp and record index to each item."""
    now = datetime.now(tz=timezone.utc).isoformat()
    for i, item in enumerate(data):
        item["_fetched_at"] = now
        item["_index"] = i
    return data


class TransformPipeline:
    """Chain of transform functions applied sequentially to data."""

    def __init__(self, steps: list[Callable[[list[dict]], list[dict]]] | None = None) -> None:
        self.steps = steps or [clean_html_entities, normalize_whitespace, add_metadata]

    def run(self, data: list[dict]) -> list[dict]:
        """Apply all transform steps in order."""
        for step in self.steps:
            data = step(data)
        return data
