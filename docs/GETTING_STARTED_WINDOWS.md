# Get MotoScan from GitHub and build it on Windows

This guide covers getting the source code onto a Windows PC, running it with Python, and packaging it as a desktop application folder. MotoScan is a native Python/PySide6 application; it does not run in a browser.

## 1. Install the tools

Install:

- **Git for Windows** from [git-scm.com/download/win](https://git-scm.com/download/win).
- **Python 3.10 or newer, 64-bit**, from [python.org/downloads/windows](https://www.python.org/downloads/windows/). In the installer, select **Add python.exe to PATH**. The Windows `py` launcher is used below.
- A GitHub account with access to the MotoScan repository. For a private repository, sign in to GitHub or GitHub Desktop before cloning.

Close and reopen PowerShell after installing Git or Python so the updated PATH is available.

Check both commands:

```powershell
git --version
py -3 --version
```

If `py -3` reports a version older than 3.10, install a supported Python version, then check again.

## 2. Copy the repository URL from GitHub

1. Open the MotoScan repository page in GitHub.
2. Select the green **Code** button.
3. Select **HTTPS**, then copy the URL. It will look like `https://github.com/OWNER/REPOSITORY.git`.
4. Use that exact URL in the commands below. Do not type the example URL literally.

For an existing checkout, inspect its configured remote with `git remote -v`. If no remote is listed, copy the repository URL from GitHub and add it with `git remote add origin <HTTPS-URL>` before trying to push changes.

## 3. Clone the project

Open PowerShell and choose a parent folder for the checkout. Clone into a new directory; don’t clone over a non-empty folder.

```powershell
New-Item -ItemType Directory -Force "$HOME\Documents\Git Projects" | Out-Null
Set-Location "$HOME\Documents\Git Projects"
git clone https://github.com/OWNER/REPOSITORY.git MotoScan
Set-Location .\MotoScan
```

Replace the URL with the copied URL. If `MotoScan` already exists, either use the existing checkout with `Set-Location` or choose a different destination name such as `MotoScan-clean`.

Confirm that the important files are present:

```powershell
Get-ChildItem
git status
```

You should see `main.py`, `requirements.txt`, `motoscan`, and `docs`. `git status` should identify the current branch and show no unexpected changes.

### GitHub Desktop alternative

1. Install and open GitHub Desktop, then sign in.
2. Choose **File → Clone repository**.
3. Select MotoScan, choose a local path, and click **Clone**.
4. In GitHub Desktop, choose **Repository → Open in PowerShell** (or **Open in Command Prompt**).
5. Continue with the Python setup below.

## 4. Create an isolated Python environment

Run these commands from the MotoScan project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The first command creates a project-local environment. The next two install MotoScan’s runtime packages into it: PySide6, pySerial, and ReportLab. You only need to create the environment once per checkout. After pulling later code changes, activate it again and rerun `python -m pip install -r requirements.txt` if dependencies changed.

If PowerShell says script execution is disabled, allow activation for this PowerShell window only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This change ends when the PowerShell window closes. You can skip activation altogether and call the environment’s Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## 5. Run MotoScan from source

With `.venv` activated and the current directory set to the project root:

```powershell
python main.py
```

For a normal window, leave this PowerShell session open while MotoScan runs. To see startup errors, launch it from PowerShell rather than double-clicking `MotoScan.bat`.

The source checkout stores the local database at `data\motoscan.db`. That file is intentionally ignored by Git, so it stays on the computer and is not uploaded when code is pushed. Back it up before moving to another computer or making manual database changes.

## 6. Connect an adapter (optional)

1. Pair the Bluetooth adapter in **Windows Settings → Bluetooth & devices**.
2. Plug it into the vehicle’s OBD-II socket and switch on the ignition.
3. In MotoScan, open **Settings**, press **Refresh ports**, select the adapter’s Bluetooth serial COM port, then press **Connect adapter**.
4. Open **Live Diagnostics** or **Fault Codes**. A dash means that reading was not returned. Unsupported PIDs vary by vehicle.

MotoScan supports ELM327-style adapters that Windows exposes as serial COM ports. Bluetooth LE adapters that require a manufacturer-specific app or GATT protocol are not supported by this transport. MotoScan only performs read requests; it does not clear codes, actuate equipment, or control the vehicle.

## 7. Package a Windows build

The repository includes `build_windows.ps1`. It creates `.venv` if needed, installs the packages from `requirements-build.txt`, then uses PyInstaller to create a windowed, one-folder build.

From PowerShell at the project root:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build_windows.ps1
```

The packaged application is:

```text
dist\MotoScan\MotoScan.exe
```

Run it from that folder once before sharing. **Copy or zip the entire `dist\MotoScan` folder**, including its `_internal` directory; the EXE alone is not the full build. On a first run, the packaged version creates its database in:

```text
%LOCALAPPDATA%\MotoScan\motoscan.db
```

This keeps writable database files out of the packaged program folder. The source version continues to use `data\motoscan.db`.

To build a console-enabled version for diagnosing startup errors:

```powershell
.\build_windows.ps1 -Console
```

PyInstaller builds for the operating system on which it runs. Build the Windows package on Windows; a build made on macOS or Linux is not a Windows executable. The output is a portable application folder, not an installer. PyInstaller’s default one-folder bundle and windowed build options are documented in the [official manual](https://pyinstaller.org/en/stable/usage.html).

## 8. Update the checkout later

Close MotoScan, open PowerShell in the project folder, and pull a clean fast-forward update:

```powershell
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

If Git reports local source changes, stop and review them before pulling. Don’t delete or overwrite `data\motoscan.db` as part of an update. The packaged version uses its separate AppData database; back up that file separately if needed.

## Related guides

- [Troubleshooting and self-service knowledge base](TROUBLESHOOTING.md)
- [Project README](../README.md)
