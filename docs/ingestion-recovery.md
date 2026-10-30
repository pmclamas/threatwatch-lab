# Ingestion recovery validation

## Scenario

Graceful Fluent Bit stop while Cowrie and OpenSearch remain running.
Generate a Cowrie session during the interruption, then start the collector.

Validated on 2026-10-30.

## Relevant configuration

- Tail input with persistent offset database:
  /fluent-bit/state/cowrie-tail.db
- Filesystem buffer:
  /fluent-bit/state/buffer
- Read_From_Head On
- Retry_Limit False
- Generate_ID On

This test exercises reading retained Cowrie log events after collector
downtime. It does not exercise output retries during an OpenSearch outage.

## Procedure

1. Record the document count across cowrie-v1-*.
2. Stop the collector:
   sudo docker compose -f docker/compose.collector.yaml stop fluent-bit
3. Confirm the collector is exited.
4. Open a Cowrie SSH session and run:
   echo TWL-RECOVERY-20261030-01
   pwd
   exit
5. Confirm the marker has zero indexed matches while the collector is stopped.
6. Start the collector:
   sudo docker compose -f docker/compose.collector.yaml up -d fluent-bit
7. Allow ingestion to resume and locate the marker.
8. Compare session totals and event-type counts with the source JSON log.

## Observed results

Session: b2ab228bd726

| Check | Result |
|---|---:|
| Documents before interruption | 121 |
| Marker matches while collector stopped | 0 |
| Marker matches after collector start | 1 |
| Documents after recovery | 135 |
| Session events in source log | 14 |
| Session events indexed | 14 |

Source and indexed event-type counts matched:

| Event | Count |
|---|---:|
| cowrie.client.kex | 1 |
| cowrie.client.size | 1 |
| cowrie.client.var | 3 |
| cowrie.client.version | 1 |
| cowrie.command.input | 3 |
| cowrie.log.closed | 1 |
| cowrie.login.success | 1 |
| cowrie.session.closed | 1 |
| cowrie.session.connect | 1 |
| cowrie.session.params | 1 |

No loss or duplication was observed at the count and event-type level
in this controlled test.

## Validation limits

- No full record-by-record equality comparison performed.
- No exactly-once delivery guarantee established.
- Abrupt termination, host failure, log rotation during downtime,
  buffer exhaustion and OpenSearch outage remain untested.
- Recovery depends on source logs and collector state remaining available.
