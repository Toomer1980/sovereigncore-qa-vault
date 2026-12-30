# Security Policy

## Reporting a Vulnerability

Report security issues through this repository's **GitHub Issues** tab. Do not include secrets, API keys, tokens, wallet keys, or personal data in any report.

For sensitive reports, open an issue titled `Security report` with a high-level description only, and the maintainer will coordinate details privately.

## Scope

- Never commit `.env` files, API keys, access tokens, private keys, or SQLite databases containing credentials. The CI secret-leakage guard scans for common key patterns on every push.
- Rotate any credential immediately if it is ever exposed, even briefly.
- Dependencies should be kept current; report known-vulnerable dependencies via GitHub Issues.

## Supported Versions

The `main` branch is the supported version. This project syncs autonomously; fixes land on `main`.

— Thomas Toomer II (Oracle Systems) / SovereignCore
