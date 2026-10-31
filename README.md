# ThreatWatch Lab

A local cybersecurity laboratory integrating a Cowrie SSH honeypot,
automated telemetry ingestion, OpenSearch analytics and validated alerting.

The project demonstrates how to collect, investigate, detect and recover
security telemetry in a controlled environment.

## Current Status

The core pipeline is operational and validated:

- Isolated Docker networks for honeypot and SOC services.
- Persistent Cowrie logs and OpenSearch data.
- Automated event ingestion through Fluent Bit.
- A versioned Cowrie index schema.
- A dashboard for activity overview and session investigation.
- A validated discovery-command detection with scheduled alerting.
- Index retention and tested snapshot recovery.
- Tested ingestion recovery after a graceful collector interruption.

Version 1 remains in development. Final deployment documentation,
security review and demonstration preparation are still in progress.

All activity used for validation was generated in controlled laboratory
sessions. It does not represent observed real-world attacks.

## Architecture

Cowrie records SSH session events to a persistent JSON log.
Fluent Bit reads that log, removes selected sensitive fields and forwards
events over verified HTTPS to OpenSearch.

OpenSearch Dashboards provides visualization and session investigation.
An OpenSearch Alerting monitor evaluates selected command events and
maintains alerts as its condition becomes true or false.

The honeypot and SOC services use separate internal Docker networks.
The collector reads Cowrie logs through a mounted volume rather than
requiring a network connection to the honeypot.

## Technology Stack

| Component | Purpose |
|---|---|
| Cowrie | SSH honeypot and session telemetry |
| Fluent Bit 4.2.3 | Log collection, filtering and ingestion |
| OpenSearch 3.9.0 | Indexing, search, retention, snapshots and alerting |
| OpenSearch Dashboards 3.9.0 | Visualization and investigation |
| Docker and Docker Compose | Service deployment and isolation |
| Python 3 | Supporting validation and configuration scripts |

Elasticsearch, Kibana and Filebeat are not used in the current deployment.

## Validated Capabilities

### Activity investigation

The ThreatWatch — Cowrie Overview dashboard includes:

- Event, session, successful-login and command metrics.
- Event timeline and event-type distribution.
- Recorded command table.
- Saved event search for session investigation.

Dashboard export and import were validated across separate tenants.

See [dashboard documentation](dashboards/README.md).

### Detection and alerting

TWL-DET-001 — Discovery Commands identifies exact Cowrie command inputs:

- `whoami`
- `id`
- `uname -a`

The query-level monitor runs every minute with a five-minute event-time
lookback. It generates an aggregate alert when at least one event matches.

Validation covered:

- Historical matches and new positive/negative sessions.
- Positive and negative monitor dry runs.
- Manual alert creation, acknowledgement and completion.
- Scheduled alert creation and automatic completion.

These commands can have legitimate uses. A match identifies behavior
for investigation; it does not establish malicious intent.

See [detection documentation](detections/TWL-DET-001.md) and
[portable monitor definition](detections/twl-det-001-monitor.json).

### Retention and recovery

- Cowrie v1 indices become eligible for deletion 30 days after creation.
- Automatic deletion was tested using a disposable one-minute policy.
- Automatic policy attachment was validated on a new matching index.
- A baseline snapshot was created and restored under separate index names.
- Recovery checks confirmed 45 restored events and the selected session.
- Original indices remained intact.

Snapshot storage is on the same host and does not protect against host
or disk failure. Thirty-day expiry itself has not yet been observed.

See [backup and retention procedures](docs/backup-and-retention.md).

### Collector interruption recovery

A controlled test stopped Fluent Bit while Cowrie continued recording.

After the collector started again, all 14 session events were indexed.
Source and indexed event-type counts matched, with no loss or duplication
observed by those counts.

This test does not establish exactly-once delivery or cover abrupt crashes.

See [ingestion recovery validation](docs/ingestion-recovery.md).

## Running an Existing Configured Lab

The following commands assume initial configuration, local credentials,
certificates and persistent volumes are already prepared. They are not
a complete installation procedure for a fresh machine.

From the project root:

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml up -d opensearch

sudo docker compose -f docker/compose.yaml up -d

sudo docker compose -f docker/compose.collector.yaml up -d

sudo docker compose -f docker/compose.dashboards.yaml up -d
```

Check container status:

```bash
sudo docker ps -a --format 'table {{.Names}}\t{{.Status}}'
```

Obtain the Dashboards address for the local Docker host:

```bash
sudo docker inspect threatwatch-dashboards-dashboards-1 \
  --format '{{with index .NetworkSettings.Networks "threatwatch-lab_soc_net"}}http://{{.IPAddress}}:5601{{end}}'
```

To stop the lab while preserving its volumes:

```bash
sudo docker compose -f docker/compose.dashboards.yaml stop
sudo docker compose -f docker/compose.collector.yaml stop
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml stop
sudo docker compose -f docker/compose.yaml stop
```

Do not use `docker compose down -v` when data must be preserved.

## Security and Scope

- Local, controlled deployment; public honeypot exposure is outside v1.
- Telnet is disabled in the current configuration.
- Dashboards and collector connections to OpenSearch verify TLS
  certificates and hostnames.
- Browser access to Dashboards currently uses HTTP on the local Docker bridge.
- Ingestion uses a dedicated restricted service account.
- Password and message fields are removed before indexing.
- Credentials, private keys and security configuration backups must
  remain outside Git.
- The deployment uses laboratory certificates; production certificate
  lifecycle management is not implemented.

## Remaining Work

- Complete and verify fresh-installation instructions.
- Consolidate architecture evidence and an interview demonstration.
- Review access controls and remaining operational settings.
- Verify zero replicas on the next automatically created ISM history index.
- Document justified MITRE ATT&CK mappings for relevant detections.
- Review whether additional detection scenarios are needed for v1.
- Select a license before public release.

Public honeypot deployment and AI-assisted analysis are future extensions.

## Development Record

See the [development log](docs/development-log.md) for implementation
milestones, validation results and known limitations.

## License

To be determined before public release.
