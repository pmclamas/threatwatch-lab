# ThreatWatch Lab — Working instructions

## Project
Local defensive cybersecurity portfolio lab.
Stack: Cowrie, Fluent Bit, OpenSearch and OpenSearch Dashboards.
Read docs/codex-handoff.md for the current checkpoint.

## Collaboration
- Explain decisions and results in European Portuguese.
- Preserve the user's learning: explain relevant commands and changes.
- Work in focused steps with concrete validation criteria.
- Distinguish implemented, tested, inferred and still unverified behavior.
- Inspect existing files before editing; preserve unrelated changes.

## Environments
- Ubuntu-Latitude-3440 is the physical development host.
- twl-validation is the separate clean-installation validation VM.
- Identify the target environment before service or infrastructure changes.
- Do not execute fresh-install bootstrap scripts against the original lab.
- VM access must be explicitly configured; do not assume it is available.

## Credentials and data
- Do not inspect or display local .env files, private keys or security backups
  during repository reviews.
- Authorized setup scripts may consume local credentials without displaying them.
- Do not include credentials, password hashes or raw sensitive logs in Git.
- Do not delete volumes, prune Docker data, reset Git history or replace
  security configuration unless the requested task explicitly requires it.
- Keep the GitHub repository private.

## Validation and Git
- Read README.md and the documentation relevant to the task.
- Run checks appropriate to the change and report their actual results.
- A syntax check does not establish successful integration.
- Review git diff and run git diff --check after editing.
- Do not commit or push unless requested.
