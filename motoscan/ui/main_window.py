"""Main application shell and navigation."""
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QScrollArea, QVBoxLayout, QWidget

from motoscan import __version__
from motoscan.data.database import Database
from motoscan.diagnostics.simulator import DiagnosticSimulator
from motoscan.ui.dashboard import DashboardPage
from motoscan.diagnostics.worker import OBDWorker
from motoscan.ui.connection_page import ConnectionPage
from motoscan.ui.live_pages import FaultCodesPage, LiveDiagnosticsPage
from motoscan.ui.reports_page import ReportsPage
from motoscan.ui.vehicle_health_page import VehicleHealthPage
from motoscan.ui.scan_history_page import ScanHistoryPage
from motoscan.diagnostics.health import assess_vehicle_health

NAV_ITEMS = ["Overview", "Live Diagnostics", "Fault Codes", "Vehicle Health", "Scan History", "Reports", "Settings"]


class MainWindow(QMainWindow):
    connect_requested = Signal(str)
    read_requested = Signal()
    disconnect_requested = Signal()
    stop_worker_requested = Signal()

    def __init__(self, database_path: str | Path):
        super().__init__()
        self.setWindowTitle("MotoScan Desktop")
        self.resize(1440, 920)
        self.setMinimumSize(1080, 720)
        self.database = Database(database_path)
        self.database.initialize()
        self.theme = self.database.get_preference("theme", "dark")
        if self.theme not in ("dark", "light"):
            self.theme = "dark"
        self.simulator = DiagnosticSimulator()
        self.simulation_enabled = True
        self.connected = False
        self.connection_message = "Simulation mode"
        self.snapshot = self.simulator.snapshot()
        self.current_page = "Overview"
        self.read_in_flight = False
        self.manual_scan_pending = False
        self.last_scan_message = ""
        self.nav_buttons: dict[str, QPushButton] = {}
        base = QWidget()
        base.setObjectName("appRoot")
        outer = QHBoxLayout(base)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.setCentralWidget(base)
        outer.addWidget(self._sidebar())
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        outer.addLayout(right, 1)
        right.addWidget(self._header())
        self.content = QWidget()
        self.content.setObjectName("contentArea")
        self.contentLayout = QVBoxLayout(self.content)
        self.contentLayout.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setObjectName("pageScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidget(self.content)
        right.addWidget(self.scroll, 1)
        right.addWidget(self._statusbar())
        self.settings_page: ConnectionPage | None = None
        self.obd_thread = QThread(self)
        self.obd_worker = OBDWorker()
        self.obd_worker.moveToThread(self.obd_thread)
        self.connect_requested.connect(self.obd_worker.connect_port)
        self.read_requested.connect(self.obd_worker.read_snapshot)
        self.disconnect_requested.connect(self.obd_worker.disconnect)
        self.stop_worker_requested.connect(self.obd_worker.stop)
        self.obd_worker.status_changed.connect(self._on_connection_status)
        self.obd_worker.snapshot_ready.connect(self._on_snapshot)
        self.obd_worker.read_finished.connect(self._on_read_finished)
        self.obd_worker.stopped.connect(self.obd_thread.quit)
        self.obd_thread.start()
        self._set_page("Overview")
        self._apply_styles()
        self._sync_connection_indicators()

    def _sidebar(self):
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(244)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(18, 22, 18, 16)
        layout.setSpacing(5)
        brand = QHBoxLayout()
        mark = QLabel("M")
        mark.setObjectName("brandMark")
        title = QLabel("MOTOSCAN")
        title.setObjectName("brandName")
        brand.addWidget(mark)
        brand.addWidget(title)
        brand.addStretch(1)
        layout.addLayout(brand)
        subtitle = QLabel("BY RENEW RIDERS")
        subtitle.setObjectName("brandSubtitle")
        layout.addWidget(subtitle)
        layout.addSpacing(25)
        section = QLabel("WORKSPACE")
        section.setObjectName("eyebrow")
        layout.addWidget(section)
        for i, label in enumerate(NAV_ITEMS):
            button = QPushButton(f"{['◫','⌁','⚑','◉','◷','▤','⚙'][i]}   {label}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, page=label: self._set_page(page))
            self.nav_buttons[label] = button
            layout.addWidget(button)
            if label == "Vehicle Health":
                layout.addSpacing(12)
        layout.addStretch(1)
        helpLabel = QLabel("◌   ADAPTER STATUS")
        helpLabel.setObjectName("eyebrow")
        self.sidebar_status = QLabel("●  Demo mode active")
        status = self.sidebar_status
        status.setObjectName("sidebarStatus")
        layout.addWidget(helpLabel)
        layout.addWidget(status)
        return side

    def _header(self):
        header = QWidget()
        header.setObjectName("topbar")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(26, 0, 26, 0)
        layout.setSpacing(14)
        self.breadcrumb = QLabel("MOTOSCAN  /  <b>OVERVIEW</b>")
        self.breadcrumb.setObjectName("muted")
        layout.addWidget(self.breadcrumb)
        layout.addStretch(1)
        self.header_vehicle = QLabel("◉   2021 BMW 330i")
        self.header_vehicle.setObjectName("headerVehicle")
        layout.addWidget(self.header_vehicle)
        self.connection_badge = QLabel("●  SIMULATED")
        self.connection_badge.setObjectName("simulationBadge")
        layout.addWidget(self.connection_badge)
        self.theme_button = QPushButton()
        self.theme_button.setObjectName("themeButton")
        self.theme_button.clicked.connect(self.toggle_theme)
        layout.addWidget(self.theme_button)
        settings = QPushButton("⚙")
        settings.setObjectName("settingsButton")
        settings.setToolTip("Settings")
        settings.clicked.connect(lambda: self._set_page("Settings"))
        layout.addWidget(settings)
        header.setFixedHeight(64)
        return header

    def _statusbar(self):
        bar = QWidget()
        bar.setObjectName("statusbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 0, 22, 0)
        self.mode_status = QLabel(f"MotoScan Desktop  v{__version__}   ·   SIMULATION MODE")
        self.mode_status.setObjectName("smallMuted")
        right = QLabel("●  DATABASE READY     SQLite  ·  Local")
        right.setObjectName("statusGreen")
        layout.addWidget(self.mode_status)
        layout.addStretch(1)
        layout.addWidget(right)
        bar.setFixedHeight(36)
        return bar

    def _set_page(self, name: str):
        self.current_page = name
        self.settings_page = None
        self.breadcrumb.setText(f"MOTOSCAN  /  <b>{name.upper()}</b>")
        for key, button in self.nav_buttons.items():
            button.setChecked(key == name)
        while self.contentLayout.count():
            item = self.contentLayout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if name == "Overview":
            page = DashboardPage(self.snapshot, on_navigate=self._set_page, on_scan=self.start_scan)
        elif name == "Live Diagnostics":
            page = LiveDiagnosticsPage(self.snapshot, on_refresh=self.start_scan, on_connect=lambda: self._set_page("Settings"), last_scan_message=self.last_scan_message)
        elif name == "Fault Codes":
            page = FaultCodesPage(self.snapshot)
        elif name == "Vehicle Health":
            page = VehicleHealthPage(self.snapshot, on_scan=self.start_scan)
        elif name == "Scan History":
            page = ScanHistoryPage(self.database, on_new_scan=self.start_scan)
        elif name == "Reports":
            page = ReportsPage(self.snapshot)
        elif name == "Settings":
            page = ConnectionPage(self.connection_message, self.connected)
            page.connect_requested.connect(self._connect_port)
            page.disconnect_requested.connect(self.disconnect_obd)
            page.simulation_requested.connect(self.use_simulation)
            page.scan_requested.connect(self.start_scan)
            self.settings_page = page
        else:
            page = QWidget()
            page.setObjectName("placeholderPage")
            layout = QVBoxLayout(page)
            layout.setContentsMargins(34, 28, 34, 30)
            heading = QLabel(name)
            heading.setObjectName("sectionTitle")
            detail = QLabel("This workspace is ready for the next MotoScan milestone.")
            detail.setObjectName("muted")
            layout.addWidget(heading)
            layout.addWidget(detail)
            layout.addStretch(1)
        self.contentLayout.addWidget(page)

    def _connect_port(self, port: str):
        self.simulation_enabled = False
        self.connected = False
        self.connection_message = f"Connecting to {port}…"
        self.snapshot = self._empty_snapshot("CONNECTING")
        self._sync_connection_indicators()
        self._refresh_visible_data()
        self.connect_requested.emit(port)

    def disconnect_obd(self):
        self.simulation_enabled = False
        self.connected = False
        self.connection_message = "Adapter disconnected"
        self.snapshot = self._empty_snapshot("DISCONNECTED")
        self.disconnect_requested.emit()
        self._sync_connection_indicators()
        self._refresh_visible_data()

    def use_simulation(self):
        self.simulation_enabled = True
        self.connected = False
        self.connection_message = "Simulation mode"
        self.snapshot = self.simulator.snapshot()
        self.disconnect_requested.emit()
        self._sync_connection_indicators()
        self._set_page("Overview")

    def start_scan(self):
        if self.simulation_enabled:
            self.snapshot = self.simulator.snapshot()
            scan_id = self._save_scan(self.snapshot)
            self.last_scan_message = f"Simulation scan #{scan_id} saved to history."
            self._set_page("Live Diagnostics")
            return
        if not self.connected:
            self._set_page("Settings")
            if self.settings_page:
                self.settings_page.set_status("Pair your Bluetooth adapter in Windows, select its COM port, and connect first.")
            return
        self.manual_scan_pending = True
        self.last_scan_message = "Reading vehicle data..."
        self._set_page("Live Diagnostics")
        self._request_read()

    def _request_read(self):
        if self.connected and not self.read_in_flight:
            self.read_in_flight = True
            self.read_requested.emit()

    def _on_connection_status(self, message: str, connected: bool):
        self.connection_message = message
        self.connected = connected
        if connected:
            self.simulation_enabled = False
        elif not self.simulation_enabled:
            self.snapshot = self._empty_snapshot("DISCONNECTED")
            if self.manual_scan_pending:
                self.manual_scan_pending = False
                self.last_scan_message = "Scan could not be completed; no data was saved."
        self._sync_connection_indicators()
        if self.settings_page:
            self.settings_page.set_status(message)
            self.settings_page.set_connected(connected)
        self._refresh_visible_data()

    def _on_snapshot(self, snapshot):
        self.snapshot = snapshot
        if self.manual_scan_pending:
            self.manual_scan_pending = False
            scan_id = self._save_scan(snapshot)
            self.last_scan_message = f"Scan #{scan_id} saved to history."
        self._refresh_visible_data()

    def _on_read_finished(self):
        self.read_in_flight = False
        if self.connected:
            QTimer.singleShot(3500, self._request_read)

    def _refresh_visible_data(self):
        if self.current_page in ("Overview", "Live Diagnostics", "Fault Codes", "Vehicle Health"):
            position = self.scroll.verticalScrollBar().value()
            self._set_page(self.current_page)
            self.scroll.verticalScrollBar().setValue(position)

    def _save_scan(self, snapshot) -> int:
        result = assess_vehicle_health(snapshot)
        if snapshot.connection_label == "SIMULATION MODE":
            vehicle_name = "2021 BMW 330i (demo profile)"
        elif snapshot.connection_label.startswith("LIVE"):
            vehicle_name = "Connected OBD-II vehicle"
        else:
            vehicle_name = "Vehicle"
        return self.database.save_scan(snapshot, vehicle_name, result.score)

    def _sync_connection_indicators(self):
        if self.simulation_enabled:
            badge_text, side_text, mode_text = "●  SIMULATED", "●  Demo mode active", "SIMULATION MODE"
            badge_style = "simulationBadge"
            self.header_vehicle.setText("◉   2021 BMW 330i")
        elif self.connected:
            badge_text, side_text, mode_text = "●  LIVE OBD-II", f"●  {self.connection_message}", "LIVE ADAPTER DATA"
            badge_style = "liveBadge"
            self.header_vehicle.setText("◉   Generic OBD-II vehicle")
        else:
            badge_text, side_text, mode_text = "●  DISCONNECTED", "●  Adapter disconnected", "NO LIVE CONNECTION"
            badge_style = "offlineBadge"
            self.header_vehicle.setText("◉   Vehicle not connected")
        self.connection_badge.setText(badge_text)
        self.connection_badge.setObjectName(badge_style)
        self.connection_badge.style().unpolish(self.connection_badge)
        self.connection_badge.style().polish(self.connection_badge)
        self.sidebar_status.setText(side_text[:64])
        self.mode_status.setText(f"MotoScan Desktop  v{__version__}   ·   {mode_text}")

    @staticmethod
    def _empty_snapshot(label: str):
        from motoscan.diagnostics.simulator import VehicleSnapshot
        return VehicleSnapshot(
            rpm=None, coolant_c=None, battery_v=None, speed_kmh=None,
            engine_load_pct=None, intake_c=None, fuel_pct=None, fault_count=0,
            connection_label=label, dtc_codes=(),
        )

    def closeEvent(self, event):
        if self.obd_thread.isRunning():
            self.stop_worker_requested.emit()
            self.obd_thread.wait(2500)
            if self.obd_thread.isRunning():
                self.obd_thread.quit()
                self.obd_thread.wait(1000)
        super().closeEvent(event)

    def _apply_styles(self):
        self.setStyleSheet(LIGHT_STYLES if self.theme == "light" else STYLES)
        if self.theme == "dark":
            self.theme_button.setText("☼")
            self.theme_button.setToolTip("Switch to light theme")
            self.theme_button.setAccessibleName("Switch to light theme")
        else:
            self.theme_button.setText("☾")
            self.theme_button.setToolTip("Switch to dark theme")
            self.theme_button.setAccessibleName("Switch to dark theme")

    def toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self.database.set_preference("theme", self.theme)
        self._apply_styles()


STYLES = """
* { font-family: 'Segoe UI', 'Arial'; color: #E7EDF5; }
#appRoot { background: #10151C; }
#sidebar { background: #131A22; border-right: 1px solid #27323E; }
#brandMark { color: #08131D; background: #36A9FF; font-size: 17px; font-weight: 800; border-radius: 8px; min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px; qproperty-alignment: AlignCenter; }
#brandName { font-size: 17px; font-weight: 800; letter-spacing: 1px; }
#brandSubtitle { color: #718094; font-size: 9px; letter-spacing: 1.5px; margin-left: 42px; }
#eyebrow { color: #8190A2; font-size: 9px; font-weight: 700; letter-spacing: 1px; }
#navButton { color: #AAB6C5; text-align: left; border: 1px solid transparent; border-radius: 7px; padding: 11px 10px; font-size: 12px; }
#navButton:hover { background: #1C2733; color: #EAF4FF; }
#navButton:checked { color: #63B8FF; background: #172B3C; border-color: #254764; font-weight: 650; }
#sidebarStatus { color: #72D6A0; background: #14271F; border-radius: 6px; padding: 9px; font-size: 11px; }
#topbar { background: #151C25; border-bottom: 1px solid #26313D; }
#headerVehicle { color: #DCE7F4; font-weight: 650; font-size: 12px; }
#settingsButton { color: #A6B2C0; background: #202A36; border: 1px solid #2F3B49; border-radius: 7px; padding: 7px 11px; }
#contentArea { background: #10151C; }
#pageScroll { background: #10151C; border: none; }
#statusbar { background: #131A22; border-top: 1px solid #27323E; }
#smallMuted, #muted { color: #94A1B1; font-size: 11px; }
#smallMuted { font-size: 10px; }
#sectionTitle { font-size: 18px; font-weight: 700; color: #F0F5FA; }
#panel { background: #171F29; border: 1px solid #283542; border-radius: 11px; }
#vehicleName { font-size: 25px; font-weight: 700; color: #F3F7FB; margin: 1px 0; }
#warningText { color: #EAB65A; font-size: 11px; font-weight: 600; }
#carArt { color: #3FAEFF; font-size: 27px; font-weight: 500; }
#simulationBadge { color: #55B6FF; background: #152D40; border: 1px solid #244B68; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#liveBadge { color: #72D6A0; background: #14271F; border: 1px solid #27533D; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#offlineBadge { color: #F0BA59; background: #342B1B; border: 1px solid #574326; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#portCombo { background: #131B24; border: 1px solid #314252; border-radius: 6px; padding: 9px; }
#reportInput { color: #E7EDF5; background: #131B24; border: 1px solid #314252; border-radius: 6px; padding: 8px; }
#primaryButton { color: #07121B; background: #48AEF7; border: 1px solid #48AEF7; border-radius: 7px; padding: 10px 14px; font-weight: 700; font-size: 11px; }
#primaryButton:hover { background: #74C2FF; }
#primaryButton:disabled { color: #8492A1; background: #27323D; border-color: #27323D; }
#connectionStatus { color: #6EC89B; font-size: 11px; padding: 7px 0; }
#metricValue { color: #F1F5FA; font-size: 24px; font-weight: 700; }
#metricValue[tone="green"] { color: #66D59A; font-size: 19px; }
#metricValue[tone="amber"] { color: #F2B84F; }
#metricValue[tone="blue"] { color: #4BAFFF; }
#sensorValue { color: #F0F5FA; font-size: 17px; font-weight: 650; }
#faultRow { background: #131B24; border: 1px solid #263340; border-radius: 7px; }
#faultCode { color: #62B9FF; font-family: Consolas; font-size: 12px; font-weight: 700; }
#badge_amber { color: #F0BA59; background: #342B1B; padding: 5px 7px; border-radius: 4px; font-size: 9px; font-weight: 700; }
#badge_red { color: #F07C7C; background: #351F23; padding: 5px 7px; border-radius: 4px; font-size: 9px; font-weight: 700; }
#textButton { color: #5AB5FF; background: transparent; border: none; font-size: 9px; font-weight: 700; }
#actionButton { color: #C9D7E6; background: #1C2732; border: 1px solid #314252; border-radius: 7px; padding: 10px 12px; font-size: 10px; }
#actionButton:hover { background: #20384B; border-color: #3476A4; }
#statusGreen { color: #66D59A; font-size: 10px; font-weight: 600; }
#healthState_good { color: #72D6A0; background: #14271F; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_attention { color: #F0BA59; background: #342B1B; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_critical { color: #F07C7C; background: #351F23; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_unavailable { color: #AAB6C5; background: #222C37; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthRecommendation { color: #EAAF4A; font-size: 10px; }
#historyTable { color: #DDE7F1; background: #141C25; alternate-background-color: #19232E; gridline-color: #2B3947; selection-color: #F4F8FC; selection-background-color: #244967; }
#historyTable QHeaderView::section { color: #B5C2D0; background: #202B37; border: 0; border-right: 1px solid #2D3B49; padding: 7px; font-weight: 650; }
#placeholderPage { background: #10151C; }
"""

LIGHT_STYLES = """
* { font-family: 'Segoe UI', 'Arial'; color: #1D2A38; }
#appRoot { background: #EEF2F6; }
#sidebar { background: #E5EBF1; border-right: 1px solid #CDD7E1; }
#brandMark { color: #FFFFFF; background: #1689D4; font-size: 17px; font-weight: 800; border-radius: 8px; min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px; qproperty-alignment: AlignCenter; }
#brandName { color: #192938; font-size: 17px; font-weight: 800; letter-spacing: 1px; }
#brandSubtitle { color: #65778A; font-size: 9px; letter-spacing: 1.5px; margin-left: 42px; }
#eyebrow { color: #66798D; font-size: 9px; font-weight: 700; letter-spacing: 1px; }
#navButton { color: #4D5E70; text-align: left; border: 1px solid transparent; border-radius: 7px; padding: 11px 10px; font-size: 12px; }
#navButton:hover { background: #D9E4ED; color: #1C3348; }
#navButton:checked { color: #126EA9; background: #D3E9F8; border-color: #B2D8F0; font-weight: 650; }
#sidebarStatus { color: #267348; background: #D9EFE1; border-radius: 6px; padding: 9px; font-size: 11px; }
#topbar { background: #FAFCFE; border-bottom: 1px solid #D5DEE7; }
#headerVehicle { color: #26394B; font-weight: 650; font-size: 12px; }
#settingsButton, #themeButton { color: #526579; background: #EDF2F6; border: 1px solid #D1DBE4; border-radius: 7px; padding: 7px 11px; font-size: 14px; }
#settingsButton:hover, #themeButton:hover { background: #DDEAF3; border-color: #BDD4E5; }
#contentArea, #pageScroll, #placeholderPage { background: #EEF2F6; }
#pageScroll { border: none; }
#statusbar { background: #E5EBF1; border-top: 1px solid #CDD7E1; }
#smallMuted, #muted { color: #65778A; font-size: 11px; }
#smallMuted { font-size: 10px; }
#sectionTitle { color: #182838; font-size: 18px; font-weight: 700; }
#panel { background: #FFFFFF; border: 1px solid #D6E0E8; border-radius: 11px; }
#vehicleName { color: #172838; font-size: 25px; font-weight: 700; margin: 1px 0; }
#warningText { color: #A66A0C; font-size: 11px; font-weight: 600; }
#simulationBadge { color: #116DAB; background: #DCEFFC; border: 1px solid #BBDDF3; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#liveBadge { color: #267348; background: #D9EFE1; border: 1px solid #B9DEC7; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#offlineBadge { color: #95600D; background: #F8EBCF; border: 1px solid #E9D6A6; padding: 7px 10px; border-radius: 6px; font-size: 9px; font-weight: 700; letter-spacing: .7px; }
#portCombo { color: #25394C; background: #FFFFFF; border: 1px solid #C9D5DF; border-radius: 6px; padding: 9px; }
#reportInput { color: #25394C; background: #FFFFFF; border: 1px solid #C9D5DF; border-radius: 6px; padding: 8px; }
#portCombo QAbstractItemView { color: #25394C; background: #FFFFFF; selection-color: #16324A; selection-background-color: #D6EAF8; }
#primaryButton { color: #FFFFFF; background: #1689D4; border: 1px solid #1689D4; border-radius: 7px; padding: 10px 14px; font-weight: 700; font-size: 11px; }
#primaryButton:hover { background: #0877BE; }
#primaryButton:disabled { color: #708193; background: #E0E6EB; border-color: #D3DCE4; }
#connectionStatus { color: #267348; font-size: 11px; padding: 7px 0; }
#metricValue { color: #182838; font-size: 24px; font-weight: 700; }
#metricValue[tone="green"] { color: #23804C; font-size: 19px; }
#metricValue[tone="amber"] { color: #A66A0C; }
#metricValue[tone="blue"] { color: #147CB8; }
#sensorValue { color: #1A2A39; font-size: 17px; font-weight: 650; }
#faultRow { background: #F8FAFC; border: 1px solid #DCE4EB; border-radius: 7px; }
#faultCode { color: #147AB5; font-family: Consolas; font-size: 12px; font-weight: 700; }
#badge_amber { color: #94600E; background: #F8ECCF; padding: 5px 7px; border-radius: 4px; font-size: 9px; font-weight: 700; }
#badge_red { color: #B13F45; background: #F9E1E2; padding: 5px 7px; border-radius: 4px; font-size: 9px; font-weight: 700; }
#textButton { color: #147CB8; background: transparent; border: none; font-size: 9px; font-weight: 700; }
#actionButton { color: #33485B; background: #F0F4F7; border: 1px solid #D3DEE6; border-radius: 7px; padding: 10px 12px; font-size: 10px; }
#actionButton:hover { background: #E2EFF7; border-color: #B9D6E8; }
#statusGreen { color: #267348; font-size: 10px; font-weight: 600; }
#healthState_good { color: #267348; background: #D9EFE1; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_attention { color: #94600E; background: #F8ECCF; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_critical { color: #B13F45; background: #F9E1E2; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthState_unavailable { color: #586A7D; background: #E8EDF2; padding: 6px 9px; border-radius: 5px; font-size: 9px; font-weight: 700; }
#healthRecommendation { color: #96620F; font-size: 10px; }
#historyTable { color: #25394C; background: #FFFFFF; alternate-background-color: #F1F5F8; gridline-color: #D7E0E8; selection-color: #17354D; selection-background-color: #D6EAF8; }
#historyTable QHeaderView::section { color: #42576B; background: #E5EBF1; border: 0; border-right: 1px solid #D0DAE3; padding: 7px; font-weight: 650; }
QScrollBar:vertical { background: #E5EBF1; width: 12px; margin: 0; }
QScrollBar::handle:vertical { background: #BAC8D5; min-height: 24px; border-radius: 5px; }
QScrollBar::handle:vertical:hover { background: #9DADBC; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
