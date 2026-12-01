# MotoScan Project Rules

## Product direction

- Build MotoScan from scratch as an independent Android-first OBD-II diagnostic app.
- Use React Native, Expo, TypeScript, and Expo Router.
- Store user and diagnostic data locally with SQLite; design for offline use.
- Do not add login, cloud services, Supabase, Firebase, analytics, or remote data dependencies to the initial version.
- Treat iOS as a possible later target. Keep platform-specific code behind clear interfaces, while prioritizing Android behavior.
- Bluetooth Classic SPP and BLE support are future requirements. Keep transport concerns separate from vehicle protocol and UI code; do not imply a transport is implemented until it is.

## Architecture

- Keep route files in `app/` focused on navigation and screen composition.
- Put reusable UI in `src/components/`, feature screens and feature logic in `src/features/`, and shared domain types in `src/domain/`.
- Put SQLite setup, schema migrations, and repositories in `src/data/`; screens and features should use repositories rather than issuing ad hoc SQL.
- Put OBD-II parsing and protocol logic in `src/obd/`. Keep it independent of React components and Bluetooth transports.
- Define transport interfaces and platform adapters under `src/transport/`; native Android implementations can be added when Bluetooth work begins.
- Keep app-wide providers, configuration, and utilities in `src/providers/`, `src/config/`, and `src/utils/` respectively. Avoid oversized catch-all modules.
- Prefer small modules with explicit TypeScript types and one-way dependencies: routes/features -> domain/services -> data or transport interfaces.

## Implementation rules

- Write original code for this project; do not copy code from other projects.
- Use TypeScript for application code and preserve strict type checking.
- Keep the app useful without network access. Any future network feature requires explicit product approval and must not become a startup dependency.
- Store diagnostic history locally and use explicit, versioned SQLite migrations for schema changes.
- Request only Android permissions needed for a user-visible feature, and explain Bluetooth permission behavior in the UI when implemented.
- Do not commit credentials, signing keys, local machine configuration, or generated secrets.
- Use GitHub for version control. Keep changes focused and describe user-facing behavior in commit or pull request summaries.
- Add dependencies only when they support an agreed requirement; prefer Expo-compatible packages and document any native build configuration they require.
- Do not claim a feature works on a platform or adapter until it has been implemented and verified there.

## Proposed initial structure

```text
app/                    Expo Router layouts and route entry points
  (tabs)/               Main tab routes
src/
  components/           Shared presentational components
  config/               App configuration and constants
  data/
    db/                 SQLite initialization and migrations
    repositories/       Local persistence access
  domain/               Shared entities and business types
  features/
    dashboard/          Connection and vehicle status UI
    diagnostics/        Trouble-code and live-data screens
    history/            Saved scans and session history
  obd/                  OBD-II commands, parsing, and protocol services
  providers/            React context and app-level providers
  transport/            Bluetooth transport contracts and adapters
  utils/                Small shared utilities
assets/                 App icons, fonts, and static assets
```

This is a starting point, not a requirement to create empty folders before they are needed.
