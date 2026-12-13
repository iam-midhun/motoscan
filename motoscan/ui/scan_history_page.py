"""SQLite-backed list of explicitly saved scans."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from motoscan.data.database import Database
from motoscan.ui.components import Panel, SectionTitle


HEADERS = ("ID", "Date (UTC)", "Mode", "Vehicle", "RPM", "Coolant", "Voltage", "Codes", "OBD index")


class ScanHistoryPage(QWidget):
    def __init__(self, database: Database, on_new_scan=None, parent=None):
        super().__init__(parent)
        self.database = database
        self.records = database.list_scans()
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(16)
        heading = QHBoxLayout()
        heading.addWidget(SectionTitle("Scan history", "User-triggered read-only scans saved on this computer"))
        heading.addStretch(1)
        new_scan = QPushButton("Run new scan")
        new_scan.setObjectName("primaryButton")
        new_scan.clicked.connect(on_new_scan or (lambda: None))
        heading.addWidget(new_scan)
        root.addLayout(heading)
        panel = Panel()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        self.table = QTableWidget(max(1, len(self.records)), len(HEADERS))
        self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.setObjectName("historyTable")
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)
        root.addWidget(panel, 1)

        details = Panel()
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(16, 14, 16, 14)
        detail_layout.addWidget(SectionTitle("Selected scan details"))
        self.detail_label = QLabel("Select a saved scan to see its fault codes and connection source.")
        self.detail_label.setObjectName("muted")
        self.detail_label.setWordWrap(True)
        detail_layout.addWidget(self.detail_label)
        actions = QHBoxLayout()
        self.delete_button = QPushButton("Delete selected scan")
        self.delete_button.setObjectName("actionButton")
        self.delete_button.setEnabled(bool(self.records))
        self.delete_button.clicked.connect(self.delete_selected_scan)
        self.delete_status = QLabel("")
        self.delete_status.setObjectName("muted")
        actions.addWidget(self.delete_button)
        actions.addWidget(self.delete_status, 1)
        detail_layout.addLayout(actions)
        root.addWidget(details)
        self.table.itemSelectionChanged.connect(self._show_selected)
        self._populate_table()
        if self.records:
            self.table.selectRow(0)

    def _populate_table(self):
        self.table.clearSpans()
        self.table.clearContents()
        self.table.setRowCount(max(1, len(self.records)))
        for row, record in enumerate(self.records):
            values = (
                str(record["id"]), record["created_at"], record["mode"].upper(), record["vehicle_name"],
                self._format(record["rpm"]), self._format(record["coolant_c"], " C"),
                self._format(record["battery_v"], " V", precision=1),
                ", ".join(record["dtc_codes"]) or "None",
                self._format(record["health_score"], "%"),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row)
                if column == 7:
                    item.setToolTip(value)
                self.table.setItem(row, column, item)
        if not self.records:
            self.table.setSpan(0, 0, 1, len(HEADERS))
            empty = QTableWidgetItem("No scans saved yet. Use Start new scan or Run read-only scan to add one.")
            empty.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.table.setItem(0, 0, empty)
        self.table.resizeColumnsToContents()
        self.delete_button.setEnabled(bool(self.records))

    def delete_selected_scan(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        if row >= len(self.records):
            return
        record = self.records[row]
        answer = QMessageBox.question(
            self,
            "Delete scan record",
            f"Delete scan #{record['id']} from history? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if not self.database.delete_scan(int(record["id"])):
            self.delete_status.setText("The scan could not be deleted.")
            return
        self.records = self.database.list_scans()
        self.delete_status.setText(f"Scan #{record['id']} deleted.")
        self._populate_table()
        if self.records:
            self.table.selectRow(min(row, len(self.records) - 1))
        else:
            self.detail_label.setText("Select a saved scan to see its fault codes and connection source.")

    @staticmethod
    def _format(value, suffix="", precision=0):
        if value is None:
            return "-"
        if precision:
            return f"{value:.{precision}f}{suffix}"
        return f"{value}{suffix}"

    def _show_selected(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        if row >= len(self.records):
            return
        record = self.records[row]
        codes = ", ".join(record["dtc_codes"]) if record["dtc_codes"] else "No stored codes"
        pending = record["pending_dtc_codes"]
        permanent = record["permanent_dtc_codes"]
        readiness = record["readiness_monitors"]
        if readiness is None:
            readiness_summary = "Not returned"
        else:
            supported = [monitor for monitor in readiness if monitor["supported"]]
            complete = sum(bool(monitor["complete"]) for monitor in supported)
            readiness_summary = f"{complete}/{len(supported)} supported monitors complete"
        freeze = record["freeze_frame"]
        freeze_summary = "Not returned" if freeze is None else ("No stored frame" if not freeze else str(freeze))
        self.detail_label.setText(
            f"Scan #{record['id']}  |  {record['vehicle_name']}  |  {record['connection_label']}\n"
            f"Stored powertrain codes: {codes}\n"
            f"Pending codes: {'Not returned' if pending is None else (', '.join(pending) or 'None')}  |  "
            f"Permanent codes: {'Not returned' if permanent is None else (', '.join(permanent) or 'None')}  |  "
            f"MIL: {'Unavailable' if record['mil_on'] is None else ('ON' if record['mil_on'] else 'OFF')}\n"
            f"Readiness: {readiness_summary}\nFreeze frame: {freeze_summary}\n"
            f"Engine load: {self._format(record['engine_load_pct'], '%')}  |  "
            f"Intake temperature: {self._format(record['intake_c'], ' C')}  |  "
            f"Fuel level: {self._format(record['fuel_pct'], '%')}"
        )
