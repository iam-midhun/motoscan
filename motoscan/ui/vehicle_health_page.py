"""Rule-based, generic OBD-II health overview."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from motoscan.diagnostics.health import assess_vehicle_health
from motoscan.diagnostics.simulator import VehicleSnapshot
from motoscan.ui.components import GaugeWidget, Panel, SectionTitle


class VehicleHealthPage(QWidget):
    def __init__(self, snapshot: VehicleSnapshot, on_scan=None, parent=None):
        super().__init__(parent)
        result = assess_vehicle_health(snapshot)
        simulated = snapshot.connection_label == "SIMULATION MODE"
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(18)
        heading = QHBoxLayout()
        heading.addWidget(SectionTitle(
            "Vehicle health",
            "Simulated estimate" if simulated else ("Generic OBD-II indicators" if result.score is not None else "Connect and scan a vehicle to calculate an estimate"),
        ))
        heading.addStretch(1)
        scan = QPushButton("Run read-only scan")
        scan.setObjectName("primaryButton")
        scan.clicked.connect(on_scan or (lambda: None))
        heading.addWidget(scan)
        root.addLayout(heading)

        summary = Panel()
        row = QHBoxLayout(summary)
        row.setContentsMargins(22, 18, 22, 18)
        gauge = GaugeWidget("OBD health index", result.score, 100, "/ 100", "#36A9FF")
        row.addWidget(gauge)
        info = QVBoxLayout()
        state = QLabel(result.state)
        state.setObjectName(f"healthState_{result.state.lower()}")
        info.addWidget(state, 0, Qt.AlignmentFlag.AlignLeft)
        coverage = QLabel(f"Data coverage: {result.coverage}%")
        coverage.setObjectName("sensorValue")
        info.addWidget(coverage)
        note = QLabel(
            "This index reflects generic powertrain codes, coolant temperature, and control module voltage. It is a quick indicator, not a full mechanical or manufacturer-specific inspection."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        info.addWidget(note)
        if simulated:
            demo = QLabel("DEMO READINGS - NOT A REAL VEHICLE ASSESSMENT")
            demo.setObjectName("simulationBadge")
            info.addWidget(demo, 0, Qt.AlignmentFlag.AlignLeft)
        row.addLayout(info, 1)
        root.addWidget(summary)

        root.addWidget(SectionTitle("Health checks", "Unavailable readings are excluded from the score"))
        grid = QGridLayout()
        grid.setSpacing(12)
        for index, check in enumerate(result.checks):
            panel = Panel()
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(16, 14, 16, 14)
            head = QHBoxLayout()
            title = QLabel(check.name)
            title.setObjectName("sectionTitle")
            badge = QLabel(check.state)
            badge.setObjectName(f"healthState_{check.state.lower()}")
            head.addWidget(title, 1)
            head.addWidget(badge)
            layout.addLayout(head)
            reading = QLabel(check.reading)
            reading.setObjectName("sensorValue")
            detail = QLabel(check.detail)
            detail.setObjectName("muted")
            detail.setWordWrap(True)
            layout.addWidget(reading)
            layout.addWidget(detail)
            if check.recommendation:
                rec = QLabel(check.recommendation)
                rec.setObjectName("healthRecommendation")
                rec.setWordWrap(True)
                layout.addWidget(rec)
            grid.addWidget(panel, index // 2, index % 2)
        root.addLayout(grid)
        root.addStretch(1)
