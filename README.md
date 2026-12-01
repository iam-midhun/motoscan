# MotoScan

An independent Android-first OBD-II diagnostic app built with Expo, React Native, TypeScript, and Expo Router.

## Project status

This repository is at the application foundation stage. Bluetooth connectivity, OBD-II commands, and diagnostic persistence are not implemented yet.

## Development

Install dependencies with `npm install`, then start the Expo development server with `npm start`. Use `npm run android` to launch on an Android device or emulator. An Android SDK and a compatible Java Development Kit are required for local Android builds; Expo Go can be used for the current JavaScript-only starter screens.

## Product constraints

- Android is the first target; keep future iOS support possible.
- Keep core screens usable offline and persist data locally with SQLite as features are implemented.
- Do not add authentication, a cloud backend, analytics, or Bluetooth packages during the foundation stage.
- Keep OBD-II protocol code independent from the UI and transport implementation.

See [AGENTS.md](./AGENTS.md) for project architecture and contribution rules.
