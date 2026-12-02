# MotoScan

MotoScan is moving to a web-first, offline-capable Progressive Web App. The long-term product remains an independent vehicle diagnostics app, with Android as the future native target.

## Preview the PWA

```sh
cd pwa
npm install
npm run dev
```

Vite prints the local preview URL. To verify a production build locally, run `npm run build` followed by `npm run preview` from `pwa/`.

## Current status

The dashboard is a UI preview. It intentionally reports no vehicle readings and does not simulate OBD-II data. Adapter connectivity and real diagnostic scans have not been implemented. Static assets are cached for offline app-shell loading by the PWA service worker.

GitHub Actions is configured to build and deploy `pwa/` to GitHub Pages on pushes that change the PWA or its deployment workflow. The site uses the `/motoscan/` repository path.

See [AGENTS.md](./AGENTS.md) for project rules and [pwa/README.md](./pwa/README.md) for PWA development commands.
