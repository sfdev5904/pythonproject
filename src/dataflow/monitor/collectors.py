"""System metrics collectors using psutil, modeled as dataclasses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

import psutil


@dataclass(frozen=True)
class CPUStats:
    percent: float
    per_core: list[float]
    freq_mhz: float
    logical_count: int
    physical_count: int | None


@dataclass(frozen=True)
class MemoryStats:
    total_gb: float
    used_gb: float
    available_gb: float
    percent: float
    swap_total_gb: float
    swap_used_gb: float
    swap_percent: float


@dataclass(frozen=True)
class DiskPartition:
    device: str
    mountpoint: str
    fstype: str
    total_gb: float
    used_gb: float
    free_gb: float
    percent: float


@dataclass(frozen=True)
class DiskStats:
    partitions: list[DiskPartition]
    read_mb: float
    write_mb: float


@dataclass(frozen=True)
class NetworkStats:
    bytes_sent_mb: float
    bytes_recv_mb: float
    packets_sent: int
    packets_recv: int
    active_connections: int


@dataclass(frozen=True)
class SystemSnapshot:
    timestamp: str
    cpu: CPUStats
    memory: MemoryStats
    disk: DiskStats
    network: NetworkStats
    boot_time: str
    process_count: int


def _bytes_to_gb(b: int | float) -> float:
    return round(b / (1024**3), 2)


def _bytes_to_mb(b: int | float) -> float:
    return round(b / (1024**2), 2)


def collect_snapshot() -> SystemSnapshot:
    """Collect a full system metrics snapshot."""
    # CPU
    cpu_freq = psutil.cpu_freq()
    cpu = CPUStats(
        percent=psutil.cpu_percent(interval=0.1),
        per_core=psutil.cpu_percent(percpu=True),
        freq_mhz=round(cpu_freq.current, 0) if cpu_freq else 0,
        logical_count=psutil.cpu_count(logical=True) or 0,
        physical_count=psutil.cpu_count(logical=False),
    )

    # Memory
    vm = psutil.virtual_memory()
    swap = psutil.swap_memory()
    memory = MemoryStats(
        total_gb=_bytes_to_gb(vm.total),
        used_gb=_bytes_to_gb(vm.used),
        available_gb=_bytes_to_gb(vm.available),
        percent=vm.percent,
        swap_total_gb=_bytes_to_gb(swap.total),
        swap_used_gb=_bytes_to_gb(swap.used),
        swap_percent=swap.percent,
    )

    # Disk
    partitions: list[DiskPartition] = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            partitions.append(DiskPartition(
                device=part.device,
                mountpoint=part.mountpoint,
                fstype=part.fstype,
                total_gb=_bytes_to_gb(usage.total),
                used_gb=_bytes_to_gb(usage.used),
                free_gb=_bytes_to_gb(usage.free),
                percent=usage.percent,
            ))
        except PermissionError:
            continue

    io = psutil.disk_io_counters()
    disk = DiskStats(
        partitions=partitions,
        read_mb=_bytes_to_mb(io.read_bytes) if io else 0,
        write_mb=_bytes_to_mb(io.write_bytes) if io else 0,
    )

    # Network
    net = psutil.net_io_counters()
    try:
        connections = len(psutil.net_connections(kind="inet"))
    except (psutil.AccessDenied, PermissionError):
        connections = -1

    network = NetworkStats(
        bytes_sent_mb=_bytes_to_mb(net.bytes_sent) if net else 0,
        bytes_recv_mb=_bytes_to_mb(net.bytes_recv) if net else 0,
        packets_sent=net.packets_sent if net else 0,
        packets_recv=net.packets_recv if net else 0,
        active_connections=connections,
    )

    boot = datetime.fromtimestamp(psutil.boot_time(), tz=timezone.utc)

    return SystemSnapshot(
        timestamp=datetime.now(tz=timezone.utc).isoformat(),
        cpu=cpu,
        memory=memory,
        disk=disk,
        network=network,
        boot_time=boot.isoformat(),
        process_count=len(psutil.pids()),
    )
