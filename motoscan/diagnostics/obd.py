"""Read-only ELM327/OBD-II communication over Windows serial ports."""
from __future__ import annotations

import re
import time

import serial
from serial.tools import list_ports

from motoscan.diagnostics.simulator import ReadinessMonitor, VehicleSnapshot


def available_ports() -> list[tuple[str, str]]:
    """Return serial ports exposed by Windows, including paired Bluetooth SPP ports."""
    return [(port.device, port.description or "Serial device") for port in list_ports.comports()]


class ELM327Connection:
    """Minimal ELM327 client. Only initialization and standard read requests are sent."""

    BAUD_RATES = (38400, 9600, 115200)

    def __init__(self, port: str):
        self.port = port
        self.serial: serial.Serial | None = None
        self.adapter_name = "ELM327-compatible adapter"

    def connect(self) -> str:
        last_error = "No adapter response. Check the paired COM port and ignition."
        for baudrate in self.BAUD_RATES:
            try:
                self.serial = serial.Serial(self.port, baudrate=baudrate, timeout=0.15, write_timeout=4)
                time.sleep(0.25)
                self.serial.reset_input_buffer()
                identity = self._command("ATI", timeout=3)
                if not identity or "?" in identity.upper():
                    self.close()
                    continue
                self.adapter_name = identity.strip()[:80] or self.adapter_name
                for command in ("ATE0", "ATL0", "ATS1", "ATH0", "ATSP0"):
                    self._command(command, timeout=2)
                probe = self._command("0100", timeout=8)
                if "4100" not in self._compact(probe):
                    last_error = "Adapter responds, but the vehicle did not answer. Turn ignition on and check the OBD plug."
                    self.close()
                    continue
                return f"Connected · {self.adapter_name} · {self.port}"
            except (serial.SerialException, OSError, TimeoutError) as error:
                last_error = str(error)
                self.close()
                if self.serial is None and "could not open port" in last_error.lower():
                    break
        raise ConnectionError(last_error)

    def _command(self, command: str, timeout: float = 2.0) -> str:
        if not self.serial or not self.serial.is_open:
            raise ConnectionError("Adapter is disconnected")
        self.serial.reset_input_buffer()
        self.serial.write((command + "\r").encode("ascii"))
        self.serial.flush()
        deadline = time.monotonic() + timeout
        chunks = bytearray()
        while time.monotonic() < deadline:
            chunk = self.serial.read(128)
            chunks.extend(chunk)
            if b">" in chunks:
                break
        response = chunks.decode("ascii", errors="ignore").replace(">", " ")
        return " ".join(line.strip() for line in response.splitlines() if line.strip() and line.strip().upper() != command.upper())

    @staticmethod
    def _compact(response: str) -> str:
        return re.sub(r"[^0-9A-F]", "", response.upper())

    def _pid(self, pid: str, byte_count: int) -> tuple[int, ...] | None:
        response = self._command("01" + pid, timeout=2.5)
        compact = self._compact(response)
        marker = "41" + pid
        offset = compact.find(marker)
        if offset < 0:
            return None
        data = compact[offset + len(marker):offset + len(marker) + byte_count * 2]
        if len(data) < byte_count * 2:
            return None
        return tuple(int(data[index:index + 2], 16) for index in range(0, len(data), 2))

    def _mode_pid(self, mode: str, pid: str, byte_count: int, frame: str = "00") -> tuple[int, ...] | None:
        command = mode + pid + frame if mode == "02" else mode + pid
        positive = f"{int(mode, 16) + 0x40:02X}{pid}"
        marker = positive + frame if mode == "02" else positive
        response = self._command(command, timeout=3)
        compact = self._compact(response)
        offset = compact.find(marker)
        if offset < 0:
            return None
        data = compact[offset + len(marker):offset + len(marker) + byte_count * 2]
        if len(data) < byte_count * 2:
            return None
        return tuple(int(data[index:index + 2], 16) for index in range(0, len(data), 2))

    def read_snapshot(self) -> VehicleSnapshot:
        rpm_data = self._pid("0C", 2)
        temp_data = self._pid("05", 1)
        voltage_data = self._pid("42", 2)
        speed_data = self._pid("0D", 1)
        load_data = self._pid("04", 1)
        intake_data = self._pid("0F", 1)
        fuel_data = self._pid("2F", 1)
        dtcs = self.read_trouble_codes()
        pending_codes = self.read_dtc_service("07", "47")
        permanent_codes = self.read_dtc_service("0A", "4A")
        readiness_data = self._pid("01", 4)
        monitors = self.decode_readiness(readiness_data) if readiness_data else None
        mil_on = bool(readiness_data[0] & 0x80) if readiness_data else None
        freeze_frame = self.read_freeze_frame()
        rpm = ((rpm_data[0] * 256 + rpm_data[1]) // 4) if rpm_data else None
        battery = ((voltage_data[0] * 256 + voltage_data[1]) / 1000) if voltage_data else None
        engine_load = round(load_data[0] * 100 / 255) if load_data else None
        fuel = round(fuel_data[0] * 100 / 255) if fuel_data else None
        return VehicleSnapshot(
            rpm=rpm,
            coolant_c=temp_data[0] - 40 if temp_data else None,
            battery_v=battery,
            speed_kmh=speed_data[0] if speed_data else None,
            engine_load_pct=engine_load,
            intake_c=intake_data[0] - 40 if intake_data else None,
            fuel_pct=fuel,
            fault_count=len(dtcs),
            connection_label=f"LIVE · {self.port}",
            dtc_codes=tuple(dtcs),
            pending_dtc_codes=tuple(pending_codes) if pending_codes is not None else None,
            permanent_dtc_codes=tuple(permanent_codes) if permanent_codes is not None else None,
            readiness_monitors=monitors,
            mil_on=mil_on,
            freeze_frame=freeze_frame,
        )

    def read_trouble_codes(self) -> list[str]:
        return self.read_dtc_service("03", "43") or []

    def read_dtc_service(self, mode: str, response_mode: str) -> list[str] | None:
        response = self._command(mode, timeout=3)
        compact = self._compact(response)
        start = compact.find(response_mode)
        if start < 0:
            return None
        data = compact[start + len(response_mode):]
        return self.decode_dtc_bytes(data)

    @staticmethod
    def decode_dtc_bytes(data: str) -> list[str]:
        codes: list[str] = []
        for index in range(0, len(data) - 3, 4):
            try:
                first, second = int(data[index:index + 2], 16), int(data[index + 2:index + 4], 16)
            except ValueError:
                continue
            if first == 0 and second == 0:
                continue
            prefix = "PCBU"[(first >> 6) & 0x03]
            digit = (first >> 4) & 0x03
            codes.append(f"{prefix}{digit}{first & 0x0F:X}{second:02X}")
        return codes

    @staticmethod
    def decode_readiness(data: tuple[int, ...] | None) -> tuple[ReadinessMonitor, ...] | None:
        if data is None or len(data) < 4:
            return None
        byte_b, byte_c, byte_d = data[1:4]
        monitors: list[ReadinessMonitor] = []
        continuous = (("Misfire", 0), ("Fuel system", 1), ("Components", 2))
        for name, bit in continuous:
            supported = bool(byte_b & (1 << bit))
            complete = not bool(byte_b & (1 << (bit + 4))) if supported else None
            monitors.append(ReadinessMonitor(name, supported, complete))
        non_continuous = (
            "Catalyst", "Heated catalyst", "Evaporative system", "Secondary air",
            "A/C refrigerant", "Oxygen sensor", "Oxygen sensor heater", "EGR system",
        )
        for bit, name in enumerate(non_continuous):
            supported = bool(byte_c & (1 << bit))
            complete = not bool(byte_d & (1 << bit)) if supported else None
            monitors.append(ReadinessMonitor(name, supported, complete))
        return tuple(monitors)

    def read_freeze_frame(self) -> dict[str, int | float | str] | None:
        cause = self._mode_pid("02", "02", 2)
        if cause is None:
            return None
        if cause == (0, 0):
            return {}
        frame: dict[str, int | float | str] = {"dtc": self.decode_dtc_bytes(f"{cause[0]:02X}{cause[1]:02X}")[0]}
        fields = (
            ("04", "engine_load_pct", 1), ("05", "coolant_c", 1),
            ("0C", "rpm", 2), ("0D", "speed_kmh", 1),
            ("0F", "intake_c", 1), ("42", "battery_v", 2),
        )
        for pid, name, byte_count in fields:
            data = self._mode_pid("02", pid, byte_count)
            if data is None:
                continue
            if pid == "04":
                value = round(data[0] * 100 / 255)
            elif pid in ("05", "0F"):
                value = data[0] - 40
            elif pid == "0C":
                value = (data[0] * 256 + data[1]) // 4
            elif pid == "42":
                value = round((data[0] * 256 + data[1]) / 1000, 2)
            else:
                value = data[0]
            frame[name] = value
        return frame

    def close(self) -> None:
        if self.serial:
            try:
                self.serial.close()
            finally:
                self.serial = None
