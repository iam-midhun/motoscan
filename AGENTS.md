# MotoScan Project Rules

## Product

- Build MotoScan as an offline-capable Progressive Web App first. Android is the future native target; keep the web project portable for a later Android wrapper.
- Do not add login, cloud services, analytics, Supabase, or Firebase.
- Never display fabricated vehicle telemetry or diagnostic trouble codes. Clearly label unavailable data and simulated states.
- Do not claim Bluetooth or OBD-II support until a real transport, protocol implementation, and vehicle test exist.
- Keep vehicle and scan data local. Do not transmit it to a service.

## Architecture

- Keep the Vite entry point in `index.html` and React UI in `src/`.
- Keep reusable UI components separate from feature logic as the app grows.
- Isolate OBD-II domain models and parsing from UI and transport adapters.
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
