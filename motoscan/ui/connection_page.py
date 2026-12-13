"""Bluetooth serial adapter setup and simulation controls."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from motoscan.diagnostics.obd import available_ports
from motoscan.ui.components import Panel, SectionTitle


class ConnectionPage(QWidget):
    connect_requested = Signal(str)
    disconnect_requested = Signal()
    simulation_requested = Signal()
    scan_requested = Signal()

    def __init__(self, status: str, connected: bool, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 30)
        root.setSpacing(18)
        root.addWidget(SectionTitle("Adapter connection", "Connect a Bluetooth ELM327 adapter through its Windows COM port"))
        panel = Panel()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(13)
        layout.addWidget(SectionTitle("Bluetooth serial adapter", "Supports common ELM327-compatible OBD-II adapters"))
        self.instructions = QLabel("1. Pair the adapter in Windows Bluetooth settings.\n2. Plug it into the vehicle and switch the ignition on.\n3. Refresh ports, select the adapter’s outgoing COM port, then connect.")
        self.instructions.setObjectName("muted")
        self.instructions.setWordWrap(True)
        layout.addWidget(self.instructions)
        row = QHBoxLayout()
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(300)
        self.port_combo.setObjectName("portCombo")
        self.refresh_button = QPushButton("↻  Refresh ports")
        self.refresh_button.setObjectName("actionButton")
        self.refresh_button.clicked.connect(self.refresh_ports)
        self.connect_button = QPushButton("Connect adapter")
        self.connect_button.setObjectName("primaryButton")
        self.connect_button.clicked.connect(self._connect)
        self.disconnect_button = QPushButton("Disconnect")
        self.disconnect_button.setObjectName("actionButton")
        self.disconnect_button.clicked.connect(self.disconnect_requested.emit)
        row.addWidget(self.port_combo, 1)
        row.addWidget(self.refresh_button)
        row.addWidget(self.connect_button)
        row.addWidget(self.disconnect_button)
        layout.addLayout(row)
        self.status_label = QLabel(status)
        self.status_label.setObjectName("connectionStatus")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        root.addWidget(panel)

        note = Panel()
        note_layout = QVBoxLayout(note)
        note_layout.setContentsMargins(22, 18, 22, 18)
        note_layout.addWidget(SectionTitle("Read-only live data", "MotoScan reads standard OBD-II sensors and stored trouble codes. It does not clear codes or run actuator tests."))
        root.addWidget(note)
        buttons = QHBoxLayout()
        self.scan_button = QPushButton("Run read-only scan")
        self.scan_button.setObjectName("primaryButton")
        self.scan_button.clicked.connect(self.scan_requested.emit)
        demo_button = QPushButton("Use simulation mode")
        demo_button.setObjectName("actionButton")
        demo_button.clicked.connect(self.simulation_requested.emit)
        buttons.addWidget(self.scan_button)
        buttons.addWidget(demo_button)
        buttons.addStretch(1)
        root.addLayout(buttons)
        root.addStretch(1)
        self.refresh_ports()
        self.set_connected(connected)

    def refresh_ports(self):
        selected = self.port_combo.currentData()
        self.port_combo.clear()
        try:
            ports = available_ports()
        except Exception as error:
            self.port_combo.addItem(f"Port scan failed: {error}", "")
            self.connect_button.setEnabled(False)
            return
        for device, description in ports:
            self.port_combo.addItem(f"{device}  ·  {description}", device)
        if not ports:
            self.port_combo.addItem("No serial ports found — pair adapter in Windows first", "")
        if selected:
            index = self.port_combo.findData(selected)
            if index >= 0:
                self.port_combo.setCurrentIndex(index)
        self.connect_button.setEnabled(bool(ports))

    def set_status(self, text: str):
        self.status_label.setText(text)

    def set_connected(self, connected: bool):
        self.connect_button.setEnabled(not connected and self.port_combo.count() > 0 and bool(self.port_combo.currentData()))
        self.disconnect_button.setEnabled(connected)
        self.scan_button.setEnabled(connected)

    def _connect(self):
        port = self.port_combo.currentData()
        if port:
            self.connect_button.setEnabled(False)
            self.status_label.setText(f"Connecting to {port}… Keep the ignition on.")
            self.connect_requested.emit(port)
