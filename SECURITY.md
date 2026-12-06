# Security policy

## Reporting a vulnerability

If you find a security issue or an accidental disclosure in this repository:

1. Use GitHub private vulnerability reporting in the repository's **Security** tab when available.
2. Otherwise, open a short GitHub Issue describing only the location without pasting secrets, credentials, or exploit payloads, and ask for a private channel.

Do not post real credentials, private keys, or sensitive data in public Issues or Pull Requests.

## Maintenance and scope

Workpapers is maintained on a best-effort basis. `scripts/scan-secrets.py` is a lightweight pre-commit safety net for working-tree files and does not scan Git history or replace dedicated secret-scanning tools.
