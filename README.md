# MotoScan

MotoScan is moving to a web-first, offline-capable Progressive Web App. The long-term product remains an independent vehicle diagnostics app, with Android as the future native target.

## Preview the PWA

```sh
npm install
npm run dev
```

Vite prints the local preview URL. To verify the production build locally, run `npm run build` followed by `npm run preview`.

## Current capabilities

MotoScan has four locally saved themes: Dark, Light, Dark liquid, and Light liquid. The PWA can request a BLE adapter from a supported browser, connect through common FFE0, FFF0, or Nordic UART GATT serial profiles, initialize an ELM327-compatible adapter, poll standard OBD-II PIDs, and read Mode 03 trouble codes. Values are shown only when returned by the ECU. Code reading is read-only; clearing codes is not implemented.

Web Bluetooth requires a secure context (GitHub Pages HTTPS or localhost) and a supported Chromium browser such as Chrome or Edge. The current transport is BLE only. Bluetooth Classic SPP adapters and BLE adapters with other service layouts are not supported by this first transport. Browser and vehicle testing with a physical adapter is still required; the local build alone does not establish compatibility with a particular adapter or vehicle. Scan history is not persisted yet.

Static app assets are cached for offline app-shell loading by the PWA service worker. Bluetooth access still requires a live browser session and nearby adapter.

GitHub Actions is configured to build and deploy the repository root to GitHub Pages on pushes that change the PWA or its deployment workflow. The site uses the `/motoscan/` repository path.

See [AGENTS.md](./AGENTS.md) for project rules.
