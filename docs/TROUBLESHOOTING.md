# MotoScan troubleshooting knowledge base

Use the section that matches what you see. Run commands from PowerShell in the MotoScan project folder unless a step says otherwise. If MotoScan is connected to a vehicle, disconnect it before closing or restarting the app.

## Quick checks first

1. Confirm you are in the project folder:

   ```powershell
   Get-Location
   Test-Path .\main.py
   ```

   `Test-Path` should print `True`.

2. Confirm Python and Git are reachable:

   ```powershell
   py -3 --version
   git --version
   ```

3. Run the app in the foreground to see errors:

   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```

   If that path does not exist, use the setup section in [GETTING_STARTED_WINDOWS.md](GETTING_STARTED_WINDOWS.md) to create `.venv`.

## Install and launch problems

### `python` or `py` is not recognized

**Likely cause:** Python was not installed, or its launcher/PATH was not enabled.

**Fix:** Install 64-bit Python 3.10+ from python.org and enable the Python Launcher. Close and reopen PowerShell, then run `py -3 --version`. If `py` is missing but `python --version` works and shows 3.10+, replace `py -3` with `python` in the setup commands.

### `ModuleNotFoundError: No module named 'PySide6'` (or `serial` / `reportlab`)

**Likely cause:** Packages were installed into a different Python environment than the one launching MotoScan.

**Fix:** Install using the project interpreter, then launch with that same interpreter:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Check which Python a command uses with `python -c "import sys; print(sys.executable)"`. It should point inside this project’s `.venv\Scripts` folder.

### PowerShell blocks `Activate.ps1`

**Fix A:** Permit scripts in this window only, then activate:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**Fix B:** Skip activation and use `.\.venv\Scripts\python.exe` for all Python and pip commands.

### The window flashes and closes or nothing appears

**Likely cause:** A startup error is hidden by launching with a windowed shortcut.

**Fix:** Open PowerShell in the project folder and run:

```powershell
.\.venv\Scripts\python.exe main.py
```

Read the full traceback. Fix the first error shown, not just the last line. If this is a packaged build, rebuild with `.\build_windows.ps1 -Console` and run `dist\MotoScan\MotoScan.exe` from PowerShell to see the startup output.

### `ImportError: DLL load failed` while importing PySide6

**Likely cause:** Wrong Python architecture, incomplete package installation, or a damaged environment.

**Fix:** Use 64-bit Python. Reinstall packages in the project environment:

```powershell
.\.venv\Scripts\python.exe -m pip install --force-reinstall -r requirements.txt
```

If it still fails, close the app, rename `.venv` to `.venv-old`, then repeat the environment setup from the getting-started guide. Renaming retains the old environment until the new one works.

## GitHub and updates

### `git clone` says repository not found or asks for authentication

**Likely cause:** Wrong URL, private repository access not granted, or GitHub sign-in is missing.

**Fix:** Copy the HTTPS URL from the repository’s **Code** button. For a private repository, sign into GitHub Desktop or complete Git Credential Manager’s sign-in prompt. Confirm that the GitHub account has access to the repository.

### `git pull --ff-only` refuses to update

**Likely cause:** Local source changes or branch history has diverged.

**Fix:** Don’t reset or discard changes blindly. Review `git status` and `git diff`. If the changes are yours, commit or save them before updating. Ask the repository maintainer which branch is the correct release branch if histories diverged.

### My local scans disappeared after cloning or updating

**Likely cause:** MotoScan’s SQLite database is local and excluded from Git. It does not transfer through clone/pull.

**Fix:** On the old source install, copy `data\motoscan.db` to a safe backup before replacing the machine or folder. On another source checkout, close MotoScan and place the backup at `data\motoscan.db`. For packaged builds, back up `%LOCALAPPDATA%\MotoScan\motoscan.db` instead. Never commit the database to a public repository; it may contain private vehicle and report data.

## Bluetooth adapter and live readings

### No COM ports appear in MotoScan

1. Pair the adapter in Windows **Bluetooth & devices** first.
2. Open **Device Manager → Ports (COM & LPT)** and find the Bluetooth serial port created for the adapter. Some adapters create incoming and outgoing ports; try the outgoing/client port.
3. Return to MotoScan **Settings** and press **Refresh ports**.
4. If no serial port is created, check whether the adapter uses Bluetooth LE or a vendor app. MotoScan’s current adapter connection needs a serial COM port and does not speak vendor-specific BLE protocols.

### `Could not open port`, `Access is denied`, or connection timeout

- Confirm that the selected COM number matches Device Manager; ports can change after pairing or reconnecting.
- Close any other scan app or serial monitor using the adapter. Windows normally lets only one app open the COM port at once.
- Unplug and reinsert the adapter, power-cycle ignition as appropriate, press **Refresh ports**, then reconnect.
- If the adapter is still unavailable, remove and re-pair it in Windows Bluetooth settings.

### Adapter connects but says the vehicle did not answer

- Confirm the adapter is fully seated in the vehicle’s OBD-II socket.
- Switch ignition to ON. Some sensor readings, especially RPM, require the engine to be running.
- Try a fresh connection with the vehicle powered and the adapter’s status light active.
- Some vehicles need a compatible ELM327 adapter or protocol that the adapter does not support.

### Some readings show a dash or “Not returned”

This means the ECU or adapter did not return that value. It is not necessarily an app fault. Generic OBD support varies by vehicle. A common adapter may not provide coolant level, oil level, wheel alignment, manufacturer-specific modules, or other non-standard measurements.

### No fault codes are listed

If the connection is live and it says no codes were reported, that means the ECU returned no codes for that code category. Pending or permanent code modes can be unavailable on some vehicles/adapters; MotoScan labels missing responses as unavailable instead of treating them as proof that the car has no issue.

### Values look simulated

Check the top status badge. **SIMULATED** means demo data. Go to **Settings**, select the paired adapter’s COM port, and connect. Do not use simulated readings to assess a real vehicle.

### Readings stop updating

- Check that the status badge still says live/connected.
- Go to **Live Diagnostics** and press **Read now**.
- If the connection dropped, reconnect in **Settings**. A poor Bluetooth link, vehicle ignition state, or adapter power interruption can stop reads.

## Reports and scan history

### PDF export fails

- Confirm that ReportLab is installed in the same `.venv`: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- Choose a folder where your Windows account can write files, such as Documents.
- Close the PDF if it is already open in an application that locks the file, or save under a new filename.
- Check the Reports page for the displayed error message.

### Owner name or vehicle number is missing from the PDF

Enter those values on the **Reports** page before choosing **Save report as PDF...**. The fields are optional and only get added to that exported PDF; they are not saved into the database.

### Scan History has no new row

History is written when you explicitly start a scan. Routine background refreshes do not create rows. Select **Start new scan** or **Run new scan** and wait for the read to finish; then reopen **Scan History**.

### I deleted the wrong scan

Scan deletion cannot be undone in the app. If you made a database backup before deletion, close MotoScan and restore that backup. Without a backup, the deleted row cannot be recovered from the app.

## Building the Windows folder

### `build_windows.ps1` is blocked by PowerShell

Allow scripts for the current PowerShell process, then retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build_windows.ps1
```

### PyInstaller is not installed or build fails

Run the script from the project root; it creates `.venv` if missing and installs `requirements-build.txt`. For direct setup:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name MotoScan main.py
```

Read PyInstaller’s first error. Re-run `.\build_windows.ps1 -Console` if the program itself starts and then closes. If a build is stale, close MotoScan and run the script again; it invokes PyInstaller with `--clean --noconfirm`.

### The packaged app opens but can’t save scans or preferences

The packaged app writes its database to `%LOCALAPPDATA%\MotoScan\motoscan.db`. Check that the Windows user can write to `%LOCALAPPDATA%`. Don’t try to put the database beside an EXE installed under a protected folder such as Program Files.

### I copied only the EXE and it won’t start

Copy the full `dist\MotoScan` folder, including `_internal`. The default build is a one-folder package; its supporting runtime libraries are required alongside the executable.

## What to include when asking someone for help

Collect these details first to avoid guesswork:

1. Windows version (`winver`).
2. Whether this is a source run (`python main.py`) or a packaged build.
3. `py -3 --version` and, for source mode, `.\.venv\Scripts\python.exe -m pip show PySide6 pyserial reportlab`.
4. The exact command you ran and the complete error/traceback copied as text.
5. For connection problems: adapter model, COM number from Device Manager, whether Windows pairing succeeds, and the exact MotoScan status message. Don’t post your VIN, registration, owner name, or a report containing personal information publicly.

## Data backup and safe reset

Before replacing or manually editing a database, close MotoScan and copy the database to a dated backup filename. Source mode uses `data\motoscan.db`; packaged mode uses `%LOCALAPPDATA%\MotoScan\motoscan.db`.

If you need to start with a fresh database, **rename** the existing database (for example, `motoscan-backup-2026-12-13.db`) rather than deleting it. Then launch MotoScan; it creates a new empty database. To restore, close MotoScan, rename the new database aside, and restore the backup to the original location.
