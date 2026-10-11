"""Unit tests for resource telemetry and energy abstraction."""

from __future__ import annotations

import time

from src.experiments.telemetry import EnergyTracker, TelemetryTracker


def test_telemetry_tracker_samples_and_aggregates() -> None:
    tracker = TelemetryTracker(sample_interval_seconds=0.05)
    tracker.start()
    # Perform some light busywork
    _ = sum(i * i for i in range(200_000))
    time.sleep(0.15)
    telemetry = tracker.stop()

    telemetry_dict = telemetry.to_dict()
    assert telemetry.wall_clock_seconds > 0.1
    assert telemetry.mean_cpu_percent >= 0.0
    assert telemetry.peak_memory_mb > 0.0
    assert telemetry.samples_count >= 1
    assert telemetry.cpu_count_logical >= 1
    assert "platform_system" in telemetry_dict
    assert "energy" in telemetry_dict


def test_energy_abstraction_honest_unsupported() -> None:
    energy_tracker = EnergyTracker()
    energy_tracker.start()
    time.sleep(0.05)
    res = energy_tracker.stop()

    # On non-RAPL environments (such as Windows), energy should be marked as hardware_unsupported
    # and not fabricated.
    if not res.is_measured:
        assert res.energy_joules is None
        assert res.status == "hardware_unsupported"
        assert res.method == "none"
        assert "not available" in res.notes or "omitted" in res.notes
    else:
        assert res.energy_joules is not None
        assert res.status == "measured"
