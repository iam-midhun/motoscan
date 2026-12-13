# MotoScan Desktop

MotoScan Desktop is a Windows-first automotive diagnostic dashboard built with Python and PySide6. It supports simulation mode and read-only live data from common ELM327-compatible adapters that Windows exposes as serial COM ports (including Bluetooth Serial Port Profile adapters).

## Requirements

- Python 3.10 or newer
- PySide6, pySerial, and ReportLab (installed from `requirements.txt`)

## Setup and launch (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

For step-by-step GitHub cloning, Windows setup, and a packaged build, see [Get MotoScan from GitHub and build it](docs/GETTING_STARTED_WINDOWS.md). For common issues and recovery steps, see the [MotoScan troubleshooting knowledge base](docs/TROUBLESHOOTING.md).

The source version creates its SQLite database at `data/motoscan.db` in the project folder. A packaged Windows build stores it at `%LOCALAPPDATA%\MotoScan\motoscan.db`. Existing databases are migrated automatically as scan fields are added.

## Connect a Bluetooth OBD-II adapter

1. Pair the adapter with Windows in **Settings → Bluetooth & devices**.
2. Plug the adapter into the vehicle's OBD-II socket and switch the ignition on. Run the engine for live RPM readings, outdoors or in a well-ventilated area.
3. Open **Settings** in MotoScan, select the adapter's Bluetooth serial COM port, then click **Connect adapter**.
4. Select **Live Diagnostics** or click **Run read-only scan** to view readings and stored powertrain codes.

MotoScan uses automatic OBD protocol selection and tries common serial baud rates. It reads standard OBD-II sensor PIDs, Modes 03/07/0A trouble codes, PID 01 readiness data, and a small set of Mode 02 freeze-frame values when available. It never sends code-clear, actuator, or vehicle-control commands. Windows must expose the adapter as a COM port; Bluetooth LE devices that require a vendor-specific GATT protocol are not supported by this serial transport.

If no port appears, pair the adapter in Windows, click **Refresh ports**, and check Device Manager for a Bluetooth COM port. A dash for a reading means the vehicle did not return that PID.

## Save a PDF report

Open **Reports** in the sidebar and choose **Save report as PDF...**. The PDF includes the current sensor snapshot, stored powertrain fault codes, report timestamp, connection mode, and generic OBD-II scope. Simulation exports are prominently marked as demo data. Choose a destination and filename in the save dialog.

## Appearance

Use the sun/moon button in the top header to switch between dark and light themes. MotoScan saves the selected theme in its local SQLite preferences and restores it at the next launch.

## Vehicle health and scan history

- **Vehicle Health** summarizes stored powertrain codes, coolant temperature, and control module voltage returned by the current scan. The score is a generic OBD-II indicator, not an OEM health report or a substitute for a mechanical inspection.
- **Fault Codes** shows stored, pending, and permanent powertrain codes, MIL status, emissions readiness monitors, and the standard freeze-frame fields returned by the vehicle. Unsupported or unavailable responses are labelled as such.
- **Scan History** stores the snapshot when you explicitly start a scan from the dashboard, Live Diagnostics, Vehicle Health, or Scan History. It shows saved sensor values, returned trouble-code categories, readiness, freeze-frame data, connection source, and OBD health index. Select a row and choose **Delete selected scan** to remove one entry after confirmation. Periodic live refreshes are not saved as new scans.
- **Reports** lets you optionally enter an owner name and vehicle number / registration before saving the current diagnostic snapshot as a PDF. These fields are included in the PDF only and are not added to the scan database.

Scan records stay in the local SQLite database; the current milestone does not sync them to another device.

## Project layout

```text
main.py
build_windows.ps1
requirements-build.txt
docs/
  GETTING_STARTED_WINDOWS.md  GitHub clone, source setup, and Windows build steps
  TROUBLESHOOTING.md          Self-service fixes and database backup guidance
motoscan/
  data/database.py          SQLite initialization and schema
  diagnostics/simulator.py  Clearly labelled demo readings
  diagnostics/obd.py        Read-only ELM327/OBD-II serial transport
  diagnostics/worker.py     Background adapter I/O
  diagnostics/health.py     Generic OBD-II health checks and estimate
  reports/pdf_exporter.py   ReportLab PDF generation
  ui/components.py          Reusable panels, metric cards and gauges
  ui/dashboard.py           Overview dashboard
  ui/vehicle_health_page.py Vehicle health indicators
  ui/scan_history_page.py   Saved scan list and details
  ui/main_window.py         Sidebar, header, status bar and navigation
  ui/reports_page.py        Current-snapshot PDF export page
requirements.txt
```

## Current scope

The sidebar navigation is functional. Overview and Live Diagnostics show live RPM, coolant temperature, control module voltage, vehicle speed, engine load, intake temperature, fuel level, and stored powertrain trouble codes when returned by the vehicle. Fault Codes shows standard OBD-II stored/pending/permanent codes, readiness, and supported freeze-frame values. Vehicle Health calculates a clearly scoped generic OBD-II estimate. Scan History stores snapshots only when the user explicitly starts a scan; automatic live refreshes do not create history entries. Reports exports the current snapshot to PDF. PID and service support varies by vehicle and adapter. Simulation mode remains available for UI demonstration. Vehicle garage management, live charts, and manufacturer-specific inspection remain future work.
