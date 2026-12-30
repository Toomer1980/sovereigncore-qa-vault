# SovereignCore QA Automation, DR Vault & Watchdog Suite (`sovereigncore-qa-vault`)

[![CI Verification](https://github.com/Toomer1980/sovereigncore-qa-vault/actions/workflows/ci.yml/badge.svg)](https://github.com/Toomer1980/sovereigncore-qa-vault/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Autonomous Upkeep](https://img.shields.io/badge/Autonomous_Upkeep-Active-brightgreen.svg)](https://github.com/Toomer1980)

> **Automated AST/compile verification harnesses, SQLite PRAGMA integrity off-cloud vaulting, JobHunter career pipeline automation, Cloudflare HTTP/2 watchdogs, and security auditing.**

Part of the **Oracle Systems / SovereignCore** autonomous engineering portfolio architected by **Thomas Toomer II** (Oxford, NY).

---

## Repository Telemetry

| Metric | Value |
| :--- | :--- |
| **Deduplicated Verified Files** | `50` (`30` Python / `17` PowerShell / `1` Linux-Bash / `2` Web-GLSL / `0` Android-Termux) |
| **Core Stack** | Python 3.11+, PowerShell 5.1, SQLite PRAGMA Integrity, GitHub Actions CI |
| **Security Posture** | Automated pre-commit secret firewall (`.env`, API keys, tokens, and SQLite databases excluded by design) |
| **Quality Gate** | 100% Python AST compile-verified + PowerShell AST verified + GitHub Actions CI |
| **Last Verified Sync** | `2026-12-27 09:00:22 EST` |

## Key Python Modules

- `src/python/audit_24h_schedule.py`
- `src/python/audit_fixes_and_500.py`
- `src/python/audit_launches_b2b.py`
- `src/python/audit_tier2_b2b_schedule.py`
- `src/python/audit_vault_thumbs_sheet.py`
- `src/python/backup_off_onedrive.py`
- `src/python/clean_git_hygiene.py`
- `src/python/cleanup_ram_and_dupes.py`
- `src/python/diag_gmail.py`
- `src/python/disaster_recovery_vault.py`
- `src/python/fix_all_15_audit_failures.py`
- `src/python/fix_gmail.py`
- `src/python/get_tunnel.py`
- `src/python/harden_unattended_power_and_tasks.py`
- `src/python/job_engine.py`
- `src/python/local_watchdog_8010.py`
- `src/python/mine_toomer1980.py`
- `src/python/monday_watchdog.py`
- `src/python/patch_ipv4.py`
- `src/python/patch_smtp.py`
- `src/python/patch_smtp_ipv4.py`
- `src/python/patch_store_hud_and_watchdog.py`
- `src/python/prerender_unattended_batch.py`
- `src/python/qa_deep_audit.py`
- `src/python/register_tunnel.py`
- *...and 5 additional verified Python modules under `src/python/`.*

## PowerShell Automation Scripts

- `scripts/powershell/Deploy_Sovereign_Watchdog_And_Omnibus_v4.ps1`
- `scripts/powershell/Dump-TaskAudit.ps1`
- `scripts/powershell/Install_Sovereign_Omnibus_v2.ps1`
- `scripts/powershell/Run-Watchdog.ps1`
- `scripts/powershell/SovereignCore_Audit8of8_And_SmartATS_v16.ps1`
- `scripts/powershell/SovereignCore_Audit_Fixes_And_500.ps1`
- `scripts/powershell/SovereignCore_DeepRecordMiner.ps1`
- `scripts/powershell/SovereignCore_JobHunter_Master.ps1`
- `scripts/powershell/SovereignCore_Next20_Audit_Suite.ps1`
- `scripts/powershell/SovereignCore_Omnibus_365.ps1`
- `scripts/powershell/SovereignCore_Omnibus_Control.ps1`
- `scripts/powershell/SovereignCore_Omnibus_Control_v3.ps1`
- `scripts/powershell/SovereignCore_Omnibus_Control_v4.ps1`
- `scripts/powershell/SovereignCore_Omnibus_Control_v5.ps1`
- `scripts/powershell/SovereignCore_Omnibus_Control_v6.ps1`
- *...and 2 additional PowerShell automation scripts under `scripts/powershell/`.*

## Web, Storefront & 4D/5D Shader Assets

- `web/10_Dept_of_Veterans_Affairs_Medical_Records_Technician_Coder_Auditor_Resume.html`
- `web/SovereignCore_Visual_Stock_And_Audit_Board.html`

## Local Quick Start

```bash
git clone https://github.com/Toomer1980/sovereigncore-qa-vault.git
cd sovereigncore-qa-vault
pip install -r requirements.txt
python -m compileall .
```

1. Place required API keys in a local `.env` file (never commit `.env`).
2. Ensure **Python 3.11+** and **Ollama** (for local LLM inference) are installed.
3. Execute modules under `src/python/` or orchestration scripts under `scripts/powershell/`.

---

*Architected by **Thomas Toomer II** | [Portfolio Hub](https://github.com/Toomer1980) | [Live Storefront](https://sovereigncore-gateway.onrender.com/catalog)*


## SovereignCore Ecosystem

| Repo | Role |
|---|---|
| [sovereigncore](https://github.com/Toomer1980/sovereigncore) | Core platform and architecture |
| [monday_project](https://github.com/Toomer1980/monday_project) | M.O.N.D.A.Y. system |
| [sovereigncore-swarm](https://github.com/Toomer1980/sovereigncore-swarm) | Autonomous worker/supervisor swarm, UCB1 engine |
| [erebus-telemetry](https://github.com/Toomer1980/erebus-telemetry) | Signal telemetry and cross-node observability |
| [sovereigncore-commerce](https://github.com/Toomer1980/sovereigncore-commerce) | Autonomous commerce and media stack |
| [sovereigncore-qa-vault](https://github.com/Toomer1980/sovereigncore-qa-vault) | QA deep-audit harness and disaster-recovery vault |
| [aigis-quant-engine](https://github.com/Toomer1980/aigis-quant-engine) | Quant and wallet automation |
| [oracle-4k-11d](https://github.com/Toomer1980/oracle-4k-11d) | 11D visual suite |
| [codex-drop](https://github.com/Toomer1980/codex-drop) | Fibonacci-capped apparel drops |
| [obsidian-cabal](https://github.com/Toomer1980/obsidian-cabal) | Fractal visual system |
| [mobius-tesseract](https://github.com/Toomer1980/mobius-tesseract) | Hyperdimensional geometry experiments |
| [sovereigncore-tarot](https://github.com/Toomer1980/sovereigncore-tarot) | Daily tarot readings |
| [sovereigncore-docs](https://github.com/Toomer1980/sovereigncore-docs) | Documentation hub |

Store: https://d71auv-1c.myshopify.com — YouTube: https://www.youtube.com/@thomastoomer-n3p

Security: see [SECURITY.md](SECURITY.md). Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md). License: MIT, see [LICENSE](LICENSE).
