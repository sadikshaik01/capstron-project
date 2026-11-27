"""Resource telemetry and energy measurement abstraction.

In accordance with project research integrity guidelines:
- Wall-clock time, CPU usage, and memory (RSS) usage are measured directly.
- If hardware energy measurement (e.g., Intel RAPL, AMD Energy Driver, IPMI) is
  not available on the execution platform, energy is explicitly marked as
  unmeasured ('hardware_unsupported') rather than fabricated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
import platform
import threading
import time
from hashlib import sha256
from typing import Any, Optional

import psutil


def hardware_fingerprint() -> str:
    """Return a non-secret, coarse host fingerprint for envelope comparison."""
    fields = {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "logical_cpus": psutil.cpu_count(logical=True),
        "physical_cpus": psutil.cpu_count(logical=False),
    }
    canonical = "|".join(f"{key}={fields[key]}" for key in sorted(fields))
    return sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EnergyMeasurement:
    """Abstraction for energy consumption reporting."""

    energy_joules: Optional[float]
    is_measured: bool
    status: str
    method: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "energy_joules": self.energy_joules,
            "is_measured": self.is_measured,
            "status": self.status,
            "method": self.method,
            "notes": self.notes,
        }


class EnergyTracker:
    """Probes the host system for available hardware energy counters.

    If no hardware energy sensor is available, it honestly reports energy as
    unmeasured without fabricating values.
    """

    def __init__(self) -> None:
        self._is_supported = False
        self._rapl_path: Optional[str] = None
        self._start_energy: Optional[float] = None
        self._detect_sensor()

    def _detect_sensor(self) -> None:
        # Check Linux sysfs RAPL if on Linux
        linux_rapl = "/sys/class/powercap/intel-rapl/intel-rapl:0/energy_uj"
        if os.path.exists(linux_rapl) and os.access(linux_rapl, os.R_OK):
            self._is_supported = True
            self._rapl_path = linux_rapl

    def start(self) -> None:
        if self._is_supported and self._rapl_path:
            try:
                with open(self._rapl_path, "r", encoding="utf-8") as f:
                    self._start_energy = float(f.read().strip())
            except OSError:
                self._is_supported = False

    def stop(self) -> EnergyMeasurement:
        if self._is_supported and self._rapl_path and self._start_energy is not None:
            try:
                with open(self._rapl_path, "r", encoding="utf-8") as f:
                    end_energy = float(f.read().strip())
                joules = (end_energy - self._start_energy) / 1e6
                return EnergyMeasurement(
                    energy_joules=max(0.0, joules),
                    is_measured=True,
                    status="measured",
                    method="linux_intel_rapl_sysfs",
                    notes="Direct hardware counter read via Intel RAPL sysfs interface.",
                )
            except OSError:
                pass

        return EnergyMeasurement(
            energy_joules=None,
            is_measured=False,
            status="hardware_unsupported",
            method="none",
            notes=(
                f"Direct hardware energy counters are not available on this platform "
                f"({platform.system()} {platform.machine()}). Energy measurement is omitted "
                f"to prevent fabricating artificial telemetry."
            ),
        )


@dataclass
class ResourceTelemetry:
    """Serializable snapshot of resource telemetry for an experiment trial or run."""

    wall_clock_seconds: float
    start_time_epoch: float
    end_time_epoch: float
    mean_cpu_percent: float
    peak_cpu_percent: float
    start_memory_mb: float
    end_memory_mb: float
    peak_memory_mb: float
    cpu_count_logical: int
    cpu_count_physical: Optional[int]
    platform_system: str
    platform_processor: str
    energy: EnergyMeasurement
    samples_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "wall_clock_seconds": round(self.wall_clock_seconds, 3),
            "start_time_epoch": self.start_time_epoch,
            "end_time_epoch": self.end_time_epoch,
            "mean_cpu_percent": round(self.mean_cpu_percent, 2),
            "peak_cpu_percent": round(self.peak_cpu_percent, 2),
            "start_memory_mb": round(self.start_memory_mb, 2),
            "end_memory_mb": round(self.end_memory_mb, 2),
            "peak_memory_mb": round(self.peak_memory_mb, 2),
            "cpu_count_logical": self.cpu_count_logical,
            "cpu_count_physical": self.cpu_count_physical,
            "platform_system": self.platform_system,
            "platform_processor": self.platform_processor,
            "energy": self.energy.to_dict(),
            "samples_count": self.samples_count,
        }


class TelemetryTracker:
    """Background sampling telemetry tracker for wall-clock, CPU, and RAM."""

    def __init__(self, sample_interval_seconds: float = 0.2) -> None:
        self.sample_interval = sample_interval_seconds
        self._process = psutil.Process()
        self._energy_tracker = EnergyTracker()

        self._start_perf: Optional[float] = None
        self._end_perf: Optional[float] = None
        self._start_epoch: Optional[float] = None
        self._end_epoch: Optional[float] = None

        self._start_memory_mb: float = 0.0
        self._cpu_samples: list[float] = []
        self._memory_samples: list[float] = []

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def __enter__(self) -> "TelemetryTracker":
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.stop()

    def start(self) -> None:
        self._process.cpu_percent(interval=None)  # Prime cpu_percent measurement
        rss_bytes = self._process.memory_info().rss
        self._start_memory_mb = rss_bytes / (1024.0 * 1024.0)
        self._memory_samples = [self._start_memory_mb]
        self._cpu_samples = []

        self._start_epoch = time.time()
        self._start_perf = time.perf_counter()
        self._energy_tracker.start()

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._sample_loop, daemon=True)
        self._thread.start()

    def _sample_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                cpu = self._process.cpu_percent(interval=None)
                rss = self._process.memory_info().rss / (1024.0 * 1024.0)
                self._cpu_samples.append(cpu)
                self._memory_samples.append(rss)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break
            time.sleep(self.sample_interval)

    def stop(self) -> ResourceTelemetry:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

        self._end_perf = time.perf_counter()
        self._end_epoch = time.time()
        energy_result = self._energy_tracker.stop()

        # Final sample
        try:
            final_cpu = self._process.cpu_percent(interval=None)
            final_memory = self._process.memory_info().rss / (1024.0 * 1024.0)
            self._cpu_samples.append(final_cpu)
            self._memory_samples.append(final_memory)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            final_memory = self._start_memory_mb

        wall_seconds = (
            self._end_perf - self._start_perf if self._start_perf is not None else 0.0
        )
        mean_cpu = (
            sum(self._cpu_samples) / len(self._cpu_samples) if self._cpu_samples else 0.0
        )
        peak_cpu = max(self._cpu_samples) if self._cpu_samples else 0.0
        peak_mem = max(self._memory_samples) if self._memory_samples else final_memory

        return ResourceTelemetry(
            wall_clock_seconds=wall_seconds,
            start_time_epoch=self._start_epoch or 0.0,
            end_time_epoch=self._end_epoch or 0.0,
            mean_cpu_percent=mean_cpu,
            peak_cpu_percent=peak_cpu,
            start_memory_mb=self._start_memory_mb,
            end_memory_mb=final_memory,
            peak_memory_mb=peak_mem,
            cpu_count_logical=psutil.cpu_count(logical=True) or 1,
            cpu_count_physical=psutil.cpu_count(logical=False),
            platform_system=platform.system(),
            platform_processor=platform.processor(),
            energy=energy_result,
            samples_count=len(self._cpu_samples),
        )
