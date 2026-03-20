# Security Guide

## Threat Model

Hamsta Logger is a **local-first** tool. No network calls are made.
All data lives on your machine.

| Threat | Mitigation |
|--------|-----------|
| Data exfiltration | No network code; no cloud sync; no telemetry |
| Accidental disclosure via Git | `data/` and `~/.hamsta_logger/` are outside the repo; `.gitignore` excludes `*.log`, `.env` |
| File corruption on crash | Atomic writes via `.tmp` → rename pattern in `ProjectStore.save()` |
| Sensitive content in plain JSON | Optional AES-256 encryption (`pip install cryptography`) — future feature |
| Injection via log content | All content is stored and displayed as plain text; no shell or SQL execution |
| Malicious `.json` in data dir | `from_dict` uses explicit key whitelisting; `json.load` is safe |

## Data Location

```
~/.hamsta_logger/
├── config.json      # Settings (no secrets)
└── data/
    ├── <uuid>.json  # One file per project
    └── ...
```

This directory is **outside** the repository. It is never committed.

## What Is NOT in Scope

- Multi-user access control (single-user tool by design)
- Network authentication
- Encrypted transport (no network transport at all)

## Reporting Vulnerabilities

Open a private issue on GitHub or email the maintainer directly.

---

@author [Hamsta-25]
TDPs
{
    time_ex  13:22:45
    date_ex  20/03/2026
    place_ex HomeToRoom
}
