# MotoScan Project Rules

## Product

- Build MotoScan as an offline-capable Progressive Web App first. Android is the future native target; keep the web project portable for a later Android wrapper.
- Do not add login, cloud services, analytics, Supabase, or Firebase.
- Never display fabricated vehicle telemetry or diagnostic trouble codes. Clearly label unavailable data and simulated states.
- Do not claim a particular adapter or vehicle has been validated until it has been tested physically. The current Web Bluetooth transport implements BLE ELM327 serial profiles (FFE0, FFF0, Nordic UART); Bluetooth Classic SPP and other BLE service layouts are unsupported.
- Show vehicle data only when received from the ECU. Never fill missing or unsupported PID values with estimates or sample values.
- Keep diagnostic operations read-only unless a separately reviewed feature explicitly requires a write operation. Do not clear codes by default.
- Keep vehicle and scan data local. Do not transmit it to a service.

## Architecture

- Keep the Vite entry point in `index.html` and React UI in `src/`.
- Keep reusable UI components separate from feature logic as the app grows.
- Isolate OBD-II domain models and parsing from UI and transport adapters.
- Keep BLE service discovery and GATT I/O in the transport layer; keep ELM command parsing and OBD-II PID decoding in the protocol/domain layer.
- Start Bluetooth device selection only from a direct user action. Web Bluetooth requires HTTPS and browser support.
- Persist app data locally and version any schema changes. Prefer browser storage suitable for offline operation; do not add a backend.
- Keep the GitHub Pages base path `/motoscan/` in the production build and `/` in local development.
- Keep the PWA service worker focused on caching the static app shell and explicitly safe assets.

## Implementation

- Write original MotoScan code. Do not copy code from another application.
- Use TypeScript and preserve strict checks.
- Keep Android first in product decisions while ensuring the PWA remains responsive on desktop and mobile browsers.
- Use GitHub Actions to build and deploy the static PWA to GitHub Pages.
- Keep dependencies minimal and prefer well-maintained packages. Do not add Bluetooth dependencies before the transport design is agreed.
- Never commit credentials, signing keys, local configuration, build output, or dependency directories.
- Verify production builds and the Pages base path after app-shell or routing changes.
