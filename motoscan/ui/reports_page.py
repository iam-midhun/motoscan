"""PDF export workflow for the current diagnostic snapshot."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QGridLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from motoscan.diagnostics.simulator import VehicleSnapshot
from motoscan.reports.pdf_exporter import export_diagnostic_pdf
from motoscan.ui.components import MetricCard, Panel, SectionTitle


class ReportsPage(QWidget):
    def __init__(self, snapshot: VehicleSnapshot, parent=None):
        super().__init__(parent)
        self.snapshot = snapshot
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(18)
        root.addWidget(SectionTitle("Diagnostic reports", "Export the current MotoScan snapshot as a shareable PDF"))

        simulated = snapshot.connection_label == "SIMULATION MODE"
        live = snapshot.connection_label.startswith("LIVE")
        mode = "Simulation" if simulated else ("Live adapter data" if live else "Disconnected")
        source = "Demo profile: 2021 BMW 330i" if simulated else (snapshot.connection_label if live else "No vehicle data connected")
        grid = QGridLayout()
        grid.setSpacing(14)
        grid.addWidget(MetricCard("Report data", mode.upper(), "Source mode", source, "amber" if simulated else ("green" if live else "blue")), 0, 0)
        grid.addWidget(MetricCard("Stored fault codes", str(snapshot.fault_count) if simulated or live else "—", "Mode 03 powertrain codes", "Read only; no codes are cleared", "amber"), 0, 1)
        rpm = "—" if snapshot.rpm is None else f"{snapshot.rpm:,}"
        grid.addWidget(MetricCard("Engine speed", rpm, "RPM", "From current snapshot", "blue"), 0, 2)
        root.addLayout(grid)

        panel = Panel()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(10)
        layout.addWidget(SectionTitle("Current scan summary", source))
        codes = ", ".join(snapshot.dtc_codes) if snapshot.dtc_codes else ("None reported" if live else "No scan codes")
        pending = "Not returned" if snapshot.pending_dtc_codes is None else (", ".join(snapshot.pending_dtc_codes) or "None reported")
        permanent = "Not returned" if snapshot.permanent_dtc_codes is None else (", ".join(snapshot.permanent_dtc_codes) or "None reported")
        mil = "Not returned" if snapshot.mil_on is None else ("ON" if snapshot.mil_on else "OFF")
        if snapshot.readiness_monitors is None:
            readiness = "Not returned"
        else:
            supported = [monitor for monitor in snapshot.readiness_monitors if monitor.supported]
            readiness = f"{sum(bool(monitor.complete) for monitor in supported)}/{len(supported)} supported monitors complete"
        freeze = "Not returned" if snapshot.freeze_frame is None else ("No stored frame" if not snapshot.freeze_frame else str(snapshot.freeze_frame))
        details = QLabel(
            f"Connection: {snapshot.connection_label}\n"
            f"Stored codes: {codes}\nPending codes: {pending}\nPermanent codes: {permanent}\n"
            f"MIL: {mil}  ·  Readiness: {readiness}\nFreeze frame: {freeze}\n"
            "The PDF includes sensor readings, fault-code categories, readiness, freeze-frame values, timestamp, and connection mode."
        )
        details.setObjectName("muted")
        details.setWordWrap(True)
        layout.addWidget(details)
        root.addWidget(panel)

        report_owner = Panel()
        owner_layout = QGridLayout(report_owner)
        owner_layout.setContentsMargins(18, 14, 18, 14)
        owner_layout.setHorizontalSpacing(14)
        owner_layout.addWidget(QLabel("Owner name"), 0, 0)
        self.owner_name = QLineEdit()
        self.owner_name.setObjectName("reportInput")
        self.owner_name.setPlaceholderText("Optional")
        owner_layout.addWidget(self.owner_name, 0, 1)
        owner_layout.addWidget(QLabel("Vehicle number / registration"), 0, 2)
        self.vehicle_number = QLineEdit()
        self.vehicle_number.setObjectName("reportInput")
        self.vehicle_number.setPlaceholderText("Optional")
        owner_layout.addWidget(self.vehicle_number, 0, 3)
        root.addWidget(report_owner)

        self.export_button = QPushButton("Save report as PDF...")
        self.export_button.setObjectName("primaryButton")
        self.export_button.clicked.connect(self._choose_export_path)
        root.addWidget(self.export_button, 0)
        self.status = QLabel("")
        self.status.setObjectName("statusGreen")
        root.addWidget(self.status)
        root.addStretch(1)

    def _choose_export_path(self):
        india_time = timezone(timedelta(hours=5, minutes=30))
        stamp = datetime.now(india_time).strftime("%Y%m%d_%H%M%S")
        default_name = f"MotoScan_Report_{stamp}.pdf"
        path, _selected_filter = QFileDialog.getSaveFileName(
            self, "Save MotoScan report", str(Path.home() / "Documents" / default_name), "PDF files (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        self.export_button.setEnabled(False)
        try:
            output = self.export_to_path(
                path,
                owner_name=self.owner_name.text().strip(),
                vehicle_number=self.vehicle_number.text().strip(),
            )
        except Exception as error:
            QMessageBox.critical(self, "PDF export failed", f"Could not save the report.\n\n{error}")
        else:
            QMessageBox.information(self, "PDF report saved", f"Your MotoScan report was saved to:\n{output}")
        finally:
            self.export_button.setEnabled(True)

    def export_to_path(self, path: str | Path, owner_name: str = "", vehicle_number: str = "") -> Path:
        """Export to a selected path; separated from the native file dialog for reuse."""
        output = export_diagnostic_pdf(path, self.snapshot, owner_name, vehicle_number)
        self.status.setText(f"Report saved: {output}")
        return output
