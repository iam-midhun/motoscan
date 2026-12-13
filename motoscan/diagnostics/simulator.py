"""Safe, deterministic simulated vehicle readings; no ECU commands are sent."""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ReadinessMonitor:
    name: str
    supported: bool
    complete: Optional[bool]


@dataclass(frozen=True)
class VehicleSnapshot:
    rpm: Optional[int] = 824
    coolant_c: Optional[int] = 91
    battery_v: Optional[float] = 14.2
    speed_kmh: Optional[int] = 0
    engine_load_pct: Optional[int] = 18
    intake_c: Optional[int] = 29
    fuel_pct: Optional[int] = 68
    fault_count: int = 2
    connection_label: str = "SIMULATION MODE"
    dtc_codes: tuple[str, ...] = ("P0171", "P0456")
    pending_dtc_codes: Optional[tuple[str, ...]] = None
    permanent_dtc_codes: Optional[tuple[str, ...]] = None
    readiness_monitors: Optional[tuple[ReadinessMonitor, ...]] = None
    mil_on: Optional[bool] = None
    freeze_frame: Optional[dict[str, int | float | str]] = None


class DiagnosticSimulator:
    """Provides clearly marked demo values for the dashboard."""

    def snapshot(self) -> VehicleSnapshot:
        monitors = (
            ReadinessMonitor("Misfire", True, True),
            ReadinessMonitor("Fuel system", True, True),
            ReadinessMonitor("Components", True, True),
            ReadinessMonitor("Catalyst", True, False),
            ReadinessMonitor("Heated catalyst", False, None),
            ReadinessMonitor("Evaporative system", True, False),
            ReadinessMonitor("Secondary air", False, None),
            ReadinessMonitor("Oxygen sensor", True, True),
            ReadinessMonitor("Oxygen sensor heater", True, True),
            ReadinessMonitor("EGR system", True, True),
        )
        return VehicleSnapshot(
            pending_dtc_codes=("P0301",),
            permanent_dtc_codes=("P0456",),
            readiness_monitors=monitors,
            mil_on=True,
            freeze_frame={"dtc": "P0171", "rpm": 1840, "coolant_c": 88, "engine_load_pct": 31, "speed_kmh": 42, "intake_c": 32},
        )
