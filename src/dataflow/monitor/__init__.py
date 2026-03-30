"""Real-time system monitoring with Rich terminal dashboard."""

from dataflow.monitor.collectors import SystemSnapshot, collect_snapshot
from dataflow.monitor.dashboard import run_dashboard

__all__ = ["SystemSnapshot", "collect_snapshot", "run_dashboard"]
