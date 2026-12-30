# Contributing

Thanks for your interest in **SovereignCore / Oracle Systems**.

## Ground Rules

- Keep changes focused: one fix or feature per pull request.
- Never commit secrets (`.env`, API keys, tokens, wallet keys, credential databases). CI runs a secret-leakage guard and Python compile checks on every push and pull request.
- Match the existing stack: Python 3.11+, PowerShell 5.1 where scripts live under `scripts/powershell/`, Bash/systemd for Linux automation.
- Verify before opening a PR: `python -m compileall .` must pass.

## Workflow

1. Fork the repository and create a feature branch.
2. Make your change with a clear commit message.
3. Open a pull request describing what changed and how you verified it.

## Issues

Bug reports and feature requests go through GitHub Issues. Include reproduction steps, expected vs. actual behavior, and your environment (OS, Python version).

Note: this repository also receives autonomous sync commits from the maintainer's SovereignCore system; maintainers may rebase or supersede conflicting changes.

— Thomas Toomer II (Oracle Systems)
