# TWL-DET-001 — Discovery Commands

## Purpose

Identify selected user and system discovery commands recorded by Cowrie.
Matches indicate behavior for investigation, not proof of malicious intent.

## Logic

- Index pattern: cowrie-v1-*
- Event: cowrie.command.input
- Exact input.keyword values: whoami, id, uname -a
- Trigger: at least one matching event
- Schedule: every minute
- Lookback: five minutes, based on event @timestamp
- Severity: 4
- Monitor type: query-level
- External notification actions: none

The query-level monitor maintains an aggregate alert for its trigger,
not a separate alert per session. Overlapping windows can evaluate
the same event more than once.

## Deployment

Source: twl-det-001-monitor.json

In Dev Tools, submit the complete source JSON as the body of:
POST _plugins/_alerting/monitors

The source starts disabled. Record the returned monitor ID, validate
execution, and enable the monitor through Alerting > Monitors.

Do not repeat creation to update an existing monitor: it creates a
separate monitor. Retain the existing monitor and trigger IDs when
preparing updates.

## Validation — 2026-10-30

| Test | Expected | Observed |
|---|---|---|
| Historical query | 6 matches across 3 sessions | Passed |
| Positive session 7ff68bd1bd0b | 3 matches | Passed |
| Negative session 5e1b57fef1b1 | 3 command events ingested, 0 matches | Passed |
| Negative monitor dry run | 0 matches, triggered=false | Passed |
| Positive monitor dry run | 3 matches, triggered=true | Passed |
| Manual alert lifecycle | ACTIVE -> ACKNOWLEDGED -> COMPLETED | Passed |
| Scheduled detection | New ACTIVE alert without manual execution | Passed |
| Scheduled completion | COMPLETED after matching events expired | Passed |

Instance-specific evidence:
- Monitor: 5QCTjKEBaveOMQ7y3ATS
- Trigger: 4QCTjKEBaveOMQ7y2wTT
- Manual alert: rQCXjKEBaveOMQ7ybQUX
- Scheduled alert: swBNjaEBaveOMQ7yAhXg

These IDs are evidence references, not portable deployment identifiers.
Tests used controlled laboratory sessions.

## Investigation

1. Identify the alert evaluation time and corresponding five-minute window.
2. Search Cowrie command events in that window using the rule's exact values.
3. Retrieve session IDs, source IPs, timestamps and commands.
4. Investigate each session's authentication and surrounding events.
5. Record the assessment; acknowledge an active alert when reviewed.

Completion means the condition became false during evaluation.
It does not establish incident resolution or host remediation.

## Limitations

- Only the three exact command strings are detected.
- Additional spaces, arguments, paths and chained commands are not covered.
- Legitimate administration can use the same commands.
- Event delivery delayed beyond the lookback can cause missed detection.
- This is a behavioral rule, not a multi-command correlation rule.
- No external notifications or per-session alerts were tested.
- The current instance remains enabled after validation.
