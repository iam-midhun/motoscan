"""Live sensor and fault-code pages."""
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from motoscan.diagnostics.simulator import VehicleSnapshot
from motoscan.ui.components import MetricCard, Panel, SectionTitle


def shown(value, suffix=""):
    return "—" if value is None else f"{value}{suffix}"


class LiveDiagnosticsPage(QWidget):
    def __init__(self, snapshot: VehicleSnapshot, on_refresh=None, on_connect=None, last_scan_message="", parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(18)
        heading = QGridLayout()
        heading.addWidget(SectionTitle("Live diagnostics", snapshot.connection_label), 0, 0)
        refresh = QPushButton("↻  Read now")
        refresh.setObjectName("primaryButton")
        refresh.clicked.connect(on_refresh or (lambda: None))
        heading.addWidget(refresh, 0, 1)
        connect = QPushButton("Adapter settings")
        connect.setObjectName("actionButton")
        connect.clicked.connect(on_connect or (lambda: None))
        heading.addWidget(connect, 0, 2)
        root.addLayout(heading)
        cards = QGridLayout()
        cards.setSpacing(14)
        values = (
            ("Engine speed", shown(snapshot.rpm), "RPM", "OBD-II PID 0C", "blue"),
            ("Coolant temperature", shown(snapshot.coolant_c), "°C", "OBD-II PID 05", "amber"),
            ("Control module voltage", shown(snapshot.battery_v), "Volts", "OBD-II PID 42", "blue"),
            ("Vehicle speed", shown(snapshot.speed_kmh), "km/h", "OBD-II PID 0D", "green"),
            ("Engine load", shown(snapshot.engine_load_pct), "Percent", "OBD-II PID 04", "blue"),
            ("Intake air temperature", shown(snapshot.intake_c), "°C", "OBD-II PID 0F", "amber"),
            ("Fuel level", shown(snapshot.fuel_pct), "Percent", "OBD-II PID 2F", "green"),
            ("Stored fault codes", str(snapshot.fault_count), "Mode 03 responses", "Read-only", "amber"),
        )
        for index, item in enumerate(values):
            cards.addWidget(MetricCard(*item), index // 4, index % 4)
        root.addLayout(cards)
        note = QLabel("A dash means the vehicle did not return that sensor. PID support varies by vehicle. Readings are requested from the standard OBD-II engine data set.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        root.addWidget(note)
        self.scan_status = QLabel(last_scan_message)
        self.scan_status.setObjectName("statusGreen")
        root.addWidget(self.scan_status)
        root.addStretch(1)


class FaultCodesPage(QWidget):
    def __init__(self, snapshot: VehicleSnapshot, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(18)
        root.addWidget(SectionTitle("Fault codes and readiness", f"Read-only OBD data · {snapshot.connection_label}"))
        top = QGridLayout()
        top.setSpacing(14)
        self._add_code_panel(top, 0, "Stored codes", snapshot.dtc_codes, "No stored codes reported")
        self._add_code_panel(top, 1, "Pending codes", snapshot.pending_dtc_codes, "No pending codes reported")
        self._add_code_panel(top, 2, "Permanent codes", snapshot.permanent_dtc_codes, "No permanent codes reported")
        root.addLayout(top)

        readiness = Panel()
        ready_layout = QVBoxLayout(readiness)
        ready_layout.setContentsMargins(20, 18, 20, 18)
        ready_layout.setSpacing(10)
        mil = "Unavailable" if snapshot.mil_on is None else ("ON" if snapshot.mil_on else "OFF")
        ready_layout.addWidget(SectionTitle("Emissions readiness", f"Malfunction indicator lamp (MIL): {mil}"))
        if snapshot.readiness_monitors is None:
            message = QLabel("Readiness data was not returned; this adapter or vehicle may not support PID 01.")
            message.setObjectName("muted")
            ready_layout.addWidget(message)
        else:
            monitors_grid = QGridLayout()
            monitors_grid.setHorizontalSpacing(20)
            monitors_grid.setVerticalSpacing(7)
            for index, monitor in enumerate(snapshot.readiness_monitors):
                if not monitor.supported:
                    state, tone = "NOT SUPPORTED", "blue"
                elif monitor.complete:
                    state, tone = "COMPLETE", "green"
                else:
                    state, tone = "NOT COMPLETE", "amber"
                row = QHBoxLayout()
                name = QLabel(monitor.name)
                name.setObjectName("muted")
                badge = QLabel(state)
                badge.setObjectName(f"badge_{tone}")
                row.addWidget(name, 1)
                row.addWidget(badge)
                monitors_grid.addLayout(row, index // 2, index % 2)
            ready_layout.addLayout(monitors_grid)
        root.addWidget(readiness)

        freeze = Panel()
        freeze_layout = QVBoxLayout(freeze)
        freeze_layout.setContentsMargins(20, 18, 20, 18)
        freeze_layout.setSpacing(8)
        freeze_layout.addWidget(SectionTitle("Freeze-frame snapshot", "Stored engine conditions captured when a fault was recorded"))
        if snapshot.freeze_frame is None:
            message = QLabel("Freeze-frame data was not returned; the vehicle may not support Mode 02 or have a stored frame.")
            message.setObjectName("muted")
            freeze_layout.addWidget(message)
        elif not snapshot.freeze_frame:
            message = QLabel("The vehicle reports no stored freeze-frame data.")
            message.setObjectName("muted")
            freeze_layout.addWidget(message)
        else:
            labels = {
                "dtc": "Triggering code", "rpm": "Engine speed", "coolant_c": "Coolant temperature",
                "engine_load_pct": "Engine load", "speed_kmh": "Vehicle speed",
                "intake_c": "Intake air temperature", "battery_v": "Control module voltage",
            }
            units = {"rpm": " RPM", "coolant_c": " °C", "engine_load_pct": "%", "speed_kmh": " km/h", "intake_c": " °C", "battery_v": " V"}
            values = [f"{labels.get(key, key)}: {value}{units.get(key, '')}" for key, value in snapshot.freeze_frame.items()]
            details = QLabel("   ·   ".join(values))
            details.setObjectName("sensorValue")
            details.setWordWrap(True)
            freeze_layout.addWidget(details)
        root.addWidget(freeze)
        root.addStretch(1)

    @staticmethod
    def _add_code_panel(grid, column, title, codes, empty_message):
        panel = Panel()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.addWidget(SectionTitle(title))
        if codes is None:
            label = QLabel("Not returned (unsupported or unavailable)")
            label.setObjectName("muted")
            layout.addWidget(label)
        elif not codes:
            label = QLabel(empty_message)
            label.setObjectName("muted")
            layout.addWidget(label)
        else:
            for code in codes:
                label = QLabel(code)
                label.setObjectName("faultCode")
                layout.addWidget(label)
        grid.addWidget(panel, 0, column)
