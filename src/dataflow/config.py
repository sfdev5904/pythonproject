"""Central configuration for DataFlow Automator."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Immutable application settings resolved from environment or defaults."""

    base_dir: Path = field(default_factory=lambda: Path.home() / ".dataflow")
    output_dir: Path = field(default_factory=lambda: Path.home() / ".dataflow" / "output")
    log_level: str = "INFO"
    watch_dir: Path = field(default_factory=lambda: Path.home() / "Downloads")
    monitor_interval: float = 1.0
    pipeline_timeout: int = 30

    @classmethod
    def from_env(cls) -> Settings:
        """Build settings from environment variables with sensible defaults."""
        base = Path(os.environ.get("DATAFLOW_BASE_DIR", Path.home() / ".dataflow"))
        return cls(
            base_dir=base,
            output_dir=Path(os.environ.get("DATAFLOW_OUTPUT_DIR", base / "output")),
            log_level=os.environ.get("DATAFLOW_LOG_LEVEL", "INFO").upper(),
            watch_dir=Path(os.environ.get("DATAFLOW_WATCH_DIR", Path.home() / "Downloads")),
            monitor_interval=float(os.environ.get("DATAFLOW_MONITOR_INTERVAL", "1.0")),
            pipeline_timeout=int(os.environ.get("DATAFLOW_PIPELINE_TIMEOUT", "30")),
        )

    def ensure_dirs(self) -> None:
        """Create required directories if they don't exist."""
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
