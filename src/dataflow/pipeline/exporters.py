"""Export pipeline data to JSON and CSV formats."""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def export_json(data: list[dict], output: Path) -> Path:
    """Export data as a formatted JSON file."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2, default=str, ensure_ascii=False))
    logger.info("Exported %d records to %s", len(data), output)
    return output


def _flatten(obj: dict, prefix: str = "") -> dict:
    """Flatten nested dicts for CSV export."""
    flat: dict = {}
    for key, value in obj.items():
        full_key = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            flat.update(_flatten(value, full_key))
        elif isinstance(value, list):
            flat[full_key] = json.dumps(value, default=str)
        else:
            flat[full_key] = value
    return flat


def export_csv(data: list[dict], output: Path) -> Path:
    """Export data as a CSV file, flattening nested structures."""
    if not data:
        logger.warning("No data to export")
        return output

    output.parent.mkdir(parents=True, exist_ok=True)
    flat_data = [_flatten(item) for item in data]

    # Collect all unique keys for headers
    all_keys: list[str] = []
    seen: set[str] = set()
    for row in flat_data:
        for key in row:
            if key not in seen:
                all_keys.append(key)
                seen.add(key)

    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(flat_data)

    logger.info("Exported %d records to %s", len(data), output)
    return output
