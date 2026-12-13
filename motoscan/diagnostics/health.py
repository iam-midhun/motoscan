"""Transparent health indicators derived from generic OBD-II readings."""
from dataclasses import dataclass

from motoscan.diagnostics.simulator import VehicleSnapshot


@dataclass(frozen=True)
class HealthCheck:
    name: str
    state: str
    reading: str
    detail: str
    recommendation: str = ""


@dataclass(frozen=True)
class VehicleHealth:
    score: int | None
    state: str
    coverage: int
    checks: tuple[HealthCheck, ...]


def assess_vehicle_health(snapshot: VehicleSnapshot) -> VehicleHealth:
    connected = snapshot.connection_label == "SIMULATION MODE" or snapshot.connection_label.startswith("LIVE")
    checks: list[HealthCheck] = []
    deductions = 0

    if connected:
        codes = tuple(snapshot.dtc_codes)
        if codes:
            deductions += min(45, 15 * len(codes))
            checks.append(HealthCheck(
                "Stored powertrain codes", "ATTENTION", f"{len(codes)} code(s)", ", ".join(codes),
                "Review the stored codes and diagnose their causes.",
            ))
        else:
            checks.append(HealthCheck("Stored powertrain codes", "GOOD", "No codes", "Mode 03 reported no stored codes."))
    else:
        checks.append(HealthCheck("Stored powertrain codes", "UNAVAILABLE", "No connection", "Connect an adapter and run a scan."))

    if snapshot.coolant_c is None:
        checks.append(HealthCheck("Coolant temperature", "UNAVAILABLE", "Not reported", "This vehicle did not return the coolant PID."))
    elif snapshot.coolant_c >= 120:
        deductions += 25
        checks.append(HealthCheck("Coolant temperature", "CRITICAL", f"{snapshot.coolant_c} C", "Temperature is unusually high.", "Stop driving if the temperature continues to rise; investigate the cooling system."))
    elif snapshot.coolant_c >= 110:
        deductions += 12
        checks.append(HealthCheck("Coolant temperature", "ATTENTION", f"{snapshot.coolant_c} C", "Temperature is elevated.", "Monitor temperature and check the cooling system if it remains high."))
    else:
        checks.append(HealthCheck("Coolant temperature", "GOOD", f"{snapshot.coolant_c} C", "No high-temperature warning from this reading."))

    if snapshot.battery_v is None:
        checks.append(HealthCheck("Control module voltage", "UNAVAILABLE", "Not reported", "This vehicle did not return the voltage PID."))
    else:
        running = snapshot.rpm is not None and snapshot.rpm > 500
        low_limit, high_limit = (13.0, 15.0) if running else (12.0, 15.0)
        if snapshot.battery_v < low_limit:
            deductions += 15
            checks.append(HealthCheck("Control module voltage", "ATTENTION", f"{snapshot.battery_v:.1f} V", "Voltage is below the general reference range.", "Check the battery, charging system, and electrical connections."))
        elif snapshot.battery_v > high_limit:
            deductions += 15
            checks.append(HealthCheck("Control module voltage", "ATTENTION", f"{snapshot.battery_v:.1f} V", "Voltage is above the general reference range.", "Have the charging system checked."))
        else:
            checks.append(HealthCheck("Control module voltage", "GOOD", f"{snapshot.battery_v:.1f} V", "Within a general reference range for the current engine state."))

    available = [check for check in checks if check.state != "UNAVAILABLE"]
    coverage = round(100 * len(available) / len(checks)) if checks else 0
    if not available:
        return VehicleHealth(None, "UNAVAILABLE", coverage, tuple(checks))
    state = "CRITICAL" if any(check.state == "CRITICAL" for check in checks) else (
        "ATTENTION" if any(check.state == "ATTENTION" for check in checks) else "GOOD"
    )
    return VehicleHealth(max(0, 100 - deductions), state, coverage, tuple(checks))
