"""Threshold-based alerting for system metrics."""

from __future__ import annotations

from dataclasses import dataclass

from rich.console import Console

from dataflow.monitor.collectors import SystemSnapshot

console = Console()


@dataclass(frozen=True)
class AlertRule:
    """A threshold-based alert rule."""

    metric: str
    threshold: float
    comparison: str = ">"  # ">" or "<"
    message: str = ""

    def check(self, value: float) -> bool:
        if self.comparison == ">":
            return value > self.threshold
        return value < self.threshold


DEFAULT_ALERTS = [
    AlertRule("cpu_percent", 90, ">", "CPU usage critically high"),
    AlertRule("memory_percent", 85, ">", "Memory usage critically high"),
    AlertRule("disk_percent", 90, ">", "Disk usage critically high"),
    AlertRule("swap_percent", 80, ">", "Swap usage high"),
]


def check_alerts(snapshot: SystemSnapshot, rules: list[AlertRule] | None = None) -> list[str]:
    """Check snapshot against alert rules, return triggered alert messages."""
    rules = rules or DEFAULT_ALERTS
    triggered: list[str] = []

    metric_values = {
        "cpu_percent": snapshot.cpu.percent,
        "memory_percent": snapshot.memory.percent,
        "swap_percent": snapshot.memory.swap_percent,
    }

    # Add max disk partition usage
    if snapshot.disk.partitions:
        metric_values["disk_percent"] = max(p.percent for p in snapshot.disk.partitions)

    for rule in rules:
        value = metric_values.get(rule.metric)
        if value is not None and rule.check(value):
            msg = f"⚠ ALERT: {rule.message} ({rule.metric}={value:.1f}% > {rule.threshold}%)"
            triggered.append(msg)

    return triggered
