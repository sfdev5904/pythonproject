"""Rich Live terminal dashboard for real-time system monitoring."""

from __future__ import annotations

import asyncio
from collections import deque

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from dataflow.monitor.alerts import check_alerts
from dataflow.monitor.collectors import SystemSnapshot, collect_snapshot

console = Console()

# Keep last 60 readings for sparklines
HISTORY_SIZE = 60


def _bar(percent: float, width: int = 20) -> Text:
    """Create a colored progress bar from a percentage."""
    filled = int(percent / 100 * width)
    empty = width - filled

    if percent >= 90:
        color = "red"
    elif percent >= 70:
        color = "yellow"
    else:
        color = "green"

    bar = Text()
    bar.append("█" * filled, style=color)
    bar.append("░" * empty, style="dim")
    bar.append(f" {percent:5.1f}%", style="bold")
    return bar


def _sparkline(history: deque[float], width: int = 30) -> str:
    """Create a Unicode sparkline from a deque of values."""
    if not history:
        return ""
    blocks = " ▁▂▃▄▅▆▇█"
    min_val = min(history)
    max_val = max(history)
    spread = max_val - min_val or 1

    recent = list(history)[-width:]
    return "".join(blocks[min(8, int((v - min_val) / spread * 8))] for v in recent)


def _build_cpu_panel(snapshot: SystemSnapshot, cpu_history: deque[float]) -> Panel:
    """Build the CPU monitoring panel."""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column("Label", style="bold", width=14)
    table.add_column("Value")

    table.add_row("Overall", _bar(snapshot.cpu.percent))
    table.add_row("Frequency", f"{snapshot.cpu.freq_mhz:.0f} MHz")
    table.add_row(
        "Cores",
        f"{snapshot.cpu.physical_count or '?'} physical / {snapshot.cpu.logical_count} logical",
    )
    table.add_row("History", _sparkline(cpu_history))

    # Per-core bars (compact: 2 per row)
    cores = snapshot.cpu.per_core
    for i in range(0, len(cores), 2):
        left = f"Core {i}: {cores[i]:5.1f}%"
        right = f"Core {i+1}: {cores[i+1]:5.1f}%" if i + 1 < len(cores) else ""
        table.add_row(left, right)

    return Panel(table, title="[bold cyan]CPU[/bold cyan]", border_style="cyan")


def _build_memory_panel(snapshot: SystemSnapshot, mem_history: deque[float]) -> Panel:
    """Build the memory monitoring panel."""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column("Label", style="bold", width=14)
    table.add_column("Value")

    m = snapshot.memory
    table.add_row("RAM Usage", _bar(m.percent))
    table.add_row("Used / Total", f"{m.used_gb:.1f} GB / {m.total_gb:.1f} GB")
    table.add_row("Available", f"{m.available_gb:.1f} GB")
    table.add_row("Swap", _bar(m.swap_percent))
    table.add_row("Swap Size", f"{m.swap_used_gb:.1f} GB / {m.swap_total_gb:.1f} GB")
    table.add_row("History", _sparkline(mem_history))

    return Panel(table, title="[bold magenta]Memory[/bold magenta]", border_style="magenta")


def _build_disk_panel(snapshot: SystemSnapshot) -> Panel:
    """Build the disk monitoring panel."""
    table = Table(show_header=True, box=None, padding=(0, 1))
    table.add_column("Mount", style="bold")
    table.add_column("Type", style="dim")
    table.add_column("Usage", min_width=28)
    table.add_column("Free", justify="right")

    for p in snapshot.disk.partitions[:6]:  # Limit to 6 partitions
        table.add_row(p.mountpoint[:20], p.fstype, _bar(p.percent), f"{p.free_gb:.1f} GB")

    io_text = f"Read: {snapshot.disk.read_mb:.0f} MB  |  Write: {snapshot.disk.write_mb:.0f} MB"
    table.add_row("", "", Text(io_text, style="dim"), "")

    return Panel(table, title="[bold green]Disk[/bold green]", border_style="green")


def _build_network_panel(snapshot: SystemSnapshot) -> Panel:
    """Build the network monitoring panel."""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column("Label", style="bold", width=14)
    table.add_column("Value")

    n = snapshot.network
    table.add_row("Sent", f"{n.bytes_sent_mb:.1f} MB ({n.packets_sent:,} pkts)")
    table.add_row("Received", f"{n.bytes_recv_mb:.1f} MB ({n.packets_recv:,} pkts)")
    conn_text = str(n.active_connections) if n.active_connections >= 0 else "N/A (elevated)"
    table.add_row("Connections", conn_text)
    table.add_row("Processes", str(snapshot.process_count))
    table.add_row("Boot Time", snapshot.boot_time[:19].replace("T", " "))

    return Panel(table, title="[bold yellow]Network & System[/bold yellow]", border_style="yellow")


def _build_layout(
    snapshot: SystemSnapshot,
    cpu_history: deque[float],
    mem_history: deque[float],
    alerts: list[str],
) -> Layout:
    """Compose the full dashboard layout."""
    layout = Layout()

    # Header
    header_text = Text()
    header_text.append("  DataFlow System Monitor", style="bold cyan")
    header_text.append(f"  |  {snapshot.timestamp[:19].replace('T', ' ')} UTC", style="dim")
    if alerts:
        header_text.append(f"  |  {len(alerts)} alert(s)", style="bold red")

    layout.split_column(
        Layout(Panel(header_text, style="on grey7"), size=3, name="header"),
        Layout(name="body"),
        Layout(name="footer", size=4),
    )

    layout["body"].split_row(
        Layout(name="left"),
        Layout(name="right"),
    )
    layout["left"].split_column(
        Layout(_build_cpu_panel(snapshot, cpu_history)),
        Layout(_build_disk_panel(snapshot)),
    )
    layout["right"].split_column(
        Layout(_build_memory_panel(snapshot, mem_history)),
        Layout(_build_network_panel(snapshot)),
    )

    # Footer with alerts
    if alerts:
        alert_text = "\n".join(alerts[-3:])
        layout["footer"].update(
            Panel(alert_text, title="[bold red]Alerts[/bold red]", border_style="red")
        )
    else:
        layout["footer"].update(
            Panel("[green]All systems nominal[/green]", title="Status", border_style="green")
        )

    return layout


async def run_dashboard(interval: float = 1.0, enable_alerts: bool = True) -> None:
    """Run the live system monitoring dashboard. Press Ctrl+C to exit."""
    cpu_history: deque[float] = deque(maxlen=HISTORY_SIZE)
    mem_history: deque[float] = deque(maxlen=HISTORY_SIZE)

    console.print("[bold cyan]Starting DataFlow System Monitor...[/bold cyan]")
    console.print("[dim]Press Ctrl+C to exit[/dim]\n")

    with Live(console=console, refresh_per_second=2, screen=True) as live:
        try:
            while True:
                snapshot = collect_snapshot()
                cpu_history.append(snapshot.cpu.percent)
                mem_history.append(snapshot.memory.percent)

                alerts = check_alerts(snapshot) if enable_alerts else []

                layout = _build_layout(snapshot, cpu_history, mem_history, alerts)
                live.update(layout)

                await asyncio.sleep(interval)
        except KeyboardInterrupt:
            pass

    console.print("\n[yellow]Monitor stopped.[/yellow]")
