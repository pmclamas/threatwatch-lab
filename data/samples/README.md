# Cowrie sample events

`cowrie-session.jsonl` contains eight selected events from a controlled
local SSH test performed on 2026-10-27. It is JSON Lines: one event per line.

The sample includes connection, successful authentication, four commands,
terminal recording closure, and session closure.

Sanitization:
- Replaced session and sensor identifiers with sample identifiers.
- Replaced IP addresses with documentation addresses.
- Replaced the client source port with a fixed example value.
- Used an explicit field allowlist, excluding passwords, free-text messages,
  client fingerprints, UUIDs, and internal recording paths.
- Preserved original timestamps, test username, commands, and durations.

This is a selected and sanitized test fixture, not a complete raw log
or evidence of real attacker activity. Its placeholder identifiers and
documentation addresses are not indicators of compromise.
