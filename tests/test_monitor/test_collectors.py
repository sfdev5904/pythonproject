"""Tests for system metric collectors."""

from dataflow.monitor.collectors import collect_snapshot


class TestCollectors:
    def test_snapshot_has_all_fields(self) -> None:
        snapshot = collect_snapshot()
        assert snapshot.timestamp
        assert snapshot.cpu.logical_count > 0
        assert snapshot.memory.total_gb > 0
        assert snapshot.process_count > 0

    def test_cpu_stats(self) -> None:
        snapshot = collect_snapshot()
        assert 0 <= snapshot.cpu.percent <= 100
        assert len(snapshot.cpu.per_core) > 0

    def test_memory_stats(self) -> None:
        snapshot = collect_snapshot()
        assert snapshot.memory.total_gb > 0
        assert snapshot.memory.used_gb > 0
        assert 0 <= snapshot.memory.percent <= 100

    def test_disk_stats(self) -> None:
        snapshot = collect_snapshot()
        assert len(snapshot.disk.partitions) > 0
        for partition in snapshot.disk.partitions:
            assert partition.total_gb > 0
            assert 0 <= partition.percent <= 100


class TestAlerts:
    def test_no_alerts_normal(self) -> None:
        from dataflow.monitor.alerts import AlertRule, check_alerts
        from dataflow.monitor.collectors import (
            CPUStats,
            DiskPartition,
            DiskStats,
            MemoryStats,
            NetworkStats,
            SystemSnapshot,
        )

        snapshot = SystemSnapshot(
            timestamp="2024-01-01T00:00:00",
            cpu=CPUStats(percent=30, per_core=[30], freq_mhz=3000, logical_count=4, physical_count=2),
            memory=MemoryStats(
                total_gb=16, used_gb=4, available_gb=12, percent=25,
                swap_total_gb=8, swap_used_gb=1, swap_percent=12.5,
            ),
            disk=DiskStats(
                partitions=[DiskPartition("C:", "/", "NTFS", 500, 200, 300, 40)],
                read_mb=100, write_mb=50,
            ),
            network=NetworkStats(bytes_sent_mb=50, bytes_recv_mb=100, packets_sent=1000, packets_recv=2000, active_connections=10),
            boot_time="2024-01-01T00:00:00",
            process_count=100,
        )

        alerts = check_alerts(snapshot)
        assert len(alerts) == 0

    def test_high_cpu_alert(self) -> None:
        from dataflow.monitor.alerts import AlertRule, check_alerts
        from dataflow.monitor.collectors import (
            CPUStats,
            DiskPartition,
            DiskStats,
            MemoryStats,
            NetworkStats,
            SystemSnapshot,
        )

        snapshot = SystemSnapshot(
            timestamp="2024-01-01T00:00:00",
            cpu=CPUStats(percent=95, per_core=[95], freq_mhz=3000, logical_count=4, physical_count=2),
            memory=MemoryStats(
                total_gb=16, used_gb=4, available_gb=12, percent=25,
                swap_total_gb=8, swap_used_gb=1, swap_percent=12.5,
            ),
            disk=DiskStats(
                partitions=[DiskPartition("C:", "/", "NTFS", 500, 200, 300, 40)],
                read_mb=100, write_mb=50,
            ),
            network=NetworkStats(bytes_sent_mb=50, bytes_recv_mb=100, packets_sent=1000, packets_recv=2000, active_connections=10),
            boot_time="2024-01-01T00:00:00",
            process_count=100,
        )

        alerts = check_alerts(snapshot)
        assert any("CPU" in a for a in alerts)
