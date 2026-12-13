"""Overview page composition."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from motoscan.diagnostics.simulator import VehicleSnapshot
from motoscan.diagnostics.health import assess_vehicle_health
from motoscan.ui.components import GaugeWidget, MetricCard, Panel, SectionTitle, VehicleSilhouette


def _shown(value, suffix=""):
    return "—" if value is None else f"{value}{suffix}"


class DashboardPage(QWidget):
    def __init__(self, snapshot: VehicleSnapshot, on_navigate=None, on_scan=None, parent=None):
        super().__init__(parent)
        self.on_navigate = on_navigate
        self.on_scan = on_scan
        self.setMinimumHeight(790)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 24, 30, 28)
        root.setSpacing(18)
        heading = QHBoxLayout()
        title = SectionTitle("Workshop overview", "Vehicle status and diagnostic snapshot")
        heading.addWidget(title)
        heading.addStretch(1)
        is_simulated = snapshot.connection_label == "SIMULATION MODE"
        is_live = snapshot.connection_label.startswith("LIVE")
        health = assess_vehicle_health(snapshot)
        sim = QLabel("●  SIMULATED DATA" if is_simulated else ("●  LIVE VEHICLE DATA" if is_live else "●  NO LIVE CONNECTION"))
        sim.setObjectName("simulationBadge")
        heading.addWidget(sim, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(heading)

        vehicle = Panel()
        vehicle.setMinimumHeight(194)
        vbox = QHBoxLayout(vehicle)
        vbox.setContentsMargins(24, 20, 25, 20)
        info = QVBoxLayout()
        tag = QLabel("ACTIVE VEHICLE   /   OBD-II")
        tag.setObjectName("eyebrow")
        name = QLabel("2021 BMW 330i" if is_simulated else ("Connected OBD-II vehicle" if is_live else "Vehicle not connected"))
        name.setObjectName("vehicleName")
        desc = QLabel("G20  •  2.0L TwinPower Turbo  •  Petrol" if is_simulated else ("Generic ELM327 adapter  •  Standard OBD-II" if is_live else "Pair and connect an adapter in Settings"))
        desc.setObjectName("muted")
        info.addWidget(tag)
        info.addWidget(name)
        info.addWidget(desc)
        info.addSpacing(13)
        status = QLabel("●  OBD-II ADAPTER    Simulated session" if is_simulated else f"●  OBD-II ADAPTER    {snapshot.connection_label}")
        status.setObjectName("warningText" if is_simulated else ("statusGreen" if is_live else "muted"))
        info.addWidget(status)
        vbox.addLayout(info, 1)
        vbox.addWidget(VehicleSilhouette(), 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(vehicle)

        summary = QGridLayout()
        summary.setSpacing(14)
        engine_state = "RUNNING" if snapshot.rpm and snapshot.rpm > 0 else ("IGNITION ON" if snapshot.rpm == 0 else "NO DATA")
        summary.addWidget(MetricCard("Engine status", engine_state, _shown(snapshot.rpm, " RPM"), "Read from engine speed PID", "green" if snapshot.rpm is not None else "blue"), 0, 0)
        summary.addWidget(MetricCard("Battery voltage", _shown(snapshot.battery_v, " V"), "Control module voltage", "Standard OBD-II reading", "blue"), 0, 1)
        fault_value = str(snapshot.fault_count) if is_simulated or is_live else "—"
        summary.addWidget(MetricCard("Stored faults", fault_value, "Diagnostic trouble codes", "Read-only Mode 03 scan", "amber"), 0, 2)
        health_tone = "green" if health.state == "GOOD" else ("amber" if health.state in ("ATTENTION", "CRITICAL") else "blue")
        health_detail = "Simulated OBD-II estimate" if is_simulated else (f"OBD-II estimate · {health.coverage}% data coverage" if is_live else "Connect to calculate an estimate")
        summary.addWidget(MetricCard("Vehicle health", _shown(health.score), "OBD-II index / 100", health_detail, health_tone), 0, 3)
        root.addLayout(summary)

        lower = QGridLayout()
        lower.setSpacing(14)
        gauges = Panel()
        gl = QVBoxLayout(gauges)
        gl.setContentsMargins(20, 16, 20, 14)
        gl.addWidget(SectionTitle("Live diagnostics", "Simulated data" if is_simulated else snapshot.connection_label))
        gaugeRow = QHBoxLayout()
        gaugeRow.addWidget(GaugeWidget("Engine speed", snapshot.rpm, 7000, "RPM", "#38A9FF"))
        gaugeRow.addWidget(GaugeWidget("Coolant temp", snapshot.coolant_c, 130, "°C", "#EAAF4A"))
        gl.addLayout(gaugeRow)
        sensors = QHBoxLayout()
        for label, value in (("ENGINE LOAD", _shown(snapshot.engine_load_pct, "%")), ("INTAKE TEMP", _shown(snapshot.intake_c, "°C")), ("FUEL LEVEL", _shown(snapshot.fuel_pct, "%"))):
            item = QVBoxLayout()
            a, b = QLabel(label), QLabel(value)
            a.setObjectName("eyebrow")
            b.setObjectName("sensorValue")
            item.addWidget(a)
            item.addWidget(b)
            sensors.addLayout(item)
        gl.addLayout(sensors)
        lower.addWidget(gauges, 0, 0, 2, 1)

        faults = Panel()
        fl = QVBoxLayout(faults)
        fl.setContentsMargins(20, 18, 20, 16)
        fh = QHBoxLayout()
        fh.addWidget(SectionTitle("Recent fault codes", f"{snapshot.fault_count} stored code(s) · read-only"))
        fh.addStretch(1)
        more = QPushButton("VIEW ALL  →")
        more.setObjectName("textButton")
        more.clicked.connect(lambda: self._navigate("Fault Codes"))
        fh.addWidget(more)
        fl.addLayout(fh)
        if snapshot.dtc_codes:
            for code in snapshot.dtc_codes[:3]:
                fl.addWidget(self._fault(code, "Stored powertrain trouble code", "SIMULATED" if is_simulated else "STORED", "amber" if is_simulated else "red"))
        else:
            no_codes = QLabel("No simulated codes" if is_simulated else ("No stored codes reported" if is_live else "Connect an adapter to read codes"))
            no_codes.setObjectName("smallMuted")
            fl.addWidget(no_codes)
        lower.addWidget(faults, 0, 1)

        actions = Panel()
        al = QVBoxLayout(actions)
        al.setContentsMargins(20, 17, 20, 16)
        al.addWidget(SectionTitle("Quick actions"))
        row = QHBoxLayout()
        for label, page in (("◉  Start new scan", "Live Diagnostics"), ("⌁  Live data", "Live Diagnostics")):
            button = QPushButton(label)
            button.setObjectName("actionButton")
            if label.startswith("◉"):
                button.clicked.connect(lambda _checked=False: self.on_scan() if self.on_scan else self._navigate("Live Diagnostics"))
            else:
                button.clicked.connect(lambda _checked=False, destination=page: self._navigate(destination))
            row.addWidget(button)
        al.addLayout(row)
        lower.addWidget(actions, 1, 1)
        root.addLayout(lower)
        root.addStretch(1)

    @staticmethod
    def _fault(code: str, text: str, state: str, tone: str) -> QWidget:
        row = QFrame()
        row.setObjectName("faultRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 10, 12, 10)
        codeLabel, desc = QLabel(code), QLabel(text)
        codeLabel.setObjectName("faultCode")
        desc.setObjectName("smallMuted")
        badge = QLabel(state)
        badge.setObjectName(f"badge_{tone}")
        layout.addWidget(codeLabel)
        layout.addWidget(desc, 1)
        layout.addWidget(badge)
        return row

    def _navigate(self, page: str) -> None:
        if self.on_navigate:
            self.on_navigate(page)
