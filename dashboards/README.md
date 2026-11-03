# ThreatWatch dashboards

## Cowrie Overview

Export: `exports/threatwatch-cowrie-overview.ndjson`

Created and validated with OpenSearch Dashboards 3.9.0.

Includes:
- One dashboard.
- Seven visualizations: four metrics, event timeline, event types,
  and recorded commands.
- One saved search for session investigation.
- One index pattern: `cowrie-v1-*`, using `@timestamp`.

The export contains saved object definitions, not indexed events.

## Import

1. Open OpenSearch Dashboards and select the target tenant.
   The source dashboard was created in the Global tenant.
2. Go to Management > Dashboards Management > Saved objects.
3. Select Import and choose the NDJSON export.
4. Review conflict options before importing. Overwrite existing objects
   only when intentionally updating this dashboard.
5. Open ThreatWatch — Cowrie Overview.
6. Select a time range covering the indexed events and clear filters.

The target cluster must contain compatible `cowrie-v1-*` indices.
Importing saved objects does not create or restore event data.

## Validation baseline

For the three controlled test sessions on 2026-10-27 and 2026-10-28:

| Indicator | All sessions | Session 6d5e4f3a5849 |
|---|---:|---:|
| Events | 45 | 15 |
| Unique sessions | 3 | 1 |
| Successful logins | 3 | 1 |
| Recorded commands | 12 | 4 |

Command counts include `exit`.
These are laboratory events, not observed real-world attacks.

## Validation scope

- Dashboard panels and session filtering validated in the source instance.
- Export contains 10 objects with all declared references present.
- Current local service passwords were checked and are absent.
- Saved object import validated on 2026-10-29 in admin's Private tenant.
- All 10 objects imported; dashboard panels loaded without errors.
- Baseline and session-filtered counts matched the validation table.
- Saved object recovery was validated using existing event data.
- Indexed event snapshot and restoration were also validated in the original
  laboratory: 45 restored events, with source indices preserved. See
  [recovery evidence and reusable procedure](../docs/backup-and-retention.md).
- Dashboard import and event recovery on a fresh installation remain pending;
  the historical counts are not acceptance values for that installation.
