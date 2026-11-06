# ThreatWatch Lab — Development Log

## Phase 1 — Environment Preparation

### Step 1.1 — System Assessment
Status: Completed

- OS: Ubuntu 26.04.1 LTS
- CPU: Intel Core i5-1235U
- RAM: 14 GiB usable
- Disk: 403 GiB available
- Git and Python verified
- Kernel vm.max_map_count: 1048576

### Step 1.2 — Docker Installation
Status: Completed

- Docker Engine: 29.9.2
- Docker Compose: v5.6.1
- Docker daemon operational
- Hello-world container executed successfully

### Step 1.3 — Network Security Assessment
Status: Completed

- UFW firewall inactive
- Docker-managed firewall rules identified
- No externally bound TCP listening services observed
- Network discovery services identified
- Initial container isolation requirements defined

### Step 1.4 — Repository Structure
Status: Completed

- Local Git repository initialized
- Main branch created
- Project directories established
- README.md and .gitignore created

## Phase 2 — Docker Infrastructure

### Step 2.1 — Docker Networks
Status: Completed

Created two internal Docker bridge networks:

- threatwatch-lab_honeypot_net
- threatwatch-lab_soc_net

Both networks validated with:

- Driver: bridge
- Internal: true

### Step 2.2 — Network Isolation Tests
Status: Completed - Preliminary validation

Test 1: Cross-network DNS resolution

Command:
docker exec twl-hp-test ping -c 2 -W 2 twl-soc-test

Result:
ping: bad address 'twl-soc-test'

Test 2: Cross-network ICMP connectivity

Command:
docker exec twl-hp-test ping -c 2 -W 2 172.19.0.2

Result:
ping: sendto: Network unreachable

Interpretation:
DNS resolution and ICMP connectivity failed as expected.

Limitations:
- TCP connectivity not yet tested.
- Container network membership to be reconfirmed.
- Host-to-container reachability not assessed.
- Docker internal networks do not provide complete
  isolation from the host.

Next:
Complete TCP and network membership validation.

Test 3: Container network membership

Honeypot:
- Network: threatwatch-lab_honeypot_net
- IP: 172.18.0.2

SOC:
- Network: threatwatch-lab_soc_net
- IP: 172.19.0.2

Test 4: Cross-network TCP connection

Command:
nc -z -w 3 172.19.0.2 8080

Result:
TCP exit code: 1

Assessment:
- Both containers belong to their intended networks.
- Cross-network DNS resolution failed.
- Cross-network ICMP traffic was unreachable.
- The TCP connection attempt failed.

Limitation:
No TCP listener was verified on the destination.
A future test with an active TCP listener is required
to conclusively validate cross-network TCP isolation.

Status:
Preliminary network isolation validation passed.

## 2026-10-27 — Local Cowrie honeypot validated

### Deployment
- Deployed Cowrie 3.1.4 with Docker Compose.
- Pinned image:
  `cowrie/cowrie@sha256:baf351038db967704dfa39f7ce860e8875c9456cdab72a9d3257c4247211050d`
- Connected Cowrie only to the existing internal honeypot network.
- Declared existing networks as external to Compose lifecycle management.
- No host ports published; local SSH testing uses the container IP on port 2222.
- Telnet disabled through environment configuration.
- Named volumes preserve Cowrie configuration and runtime data.
- Applied resource limits, dropped Linux capabilities, and enabled no-new-privileges.

### Functional validation
- Established an SSH session from the Docker host.
- Authenticated with synthetic laboratory credentials.
- Executed `whoami`, `pwd`, `uname -a`, and `exit` in the simulated shell.
- Confirmed JSON events for connection, authentication, commands,
  terminal recording closure, and session closure.
- Test session: `49d0d48e1d90`.
- Observed source: `172.18.0.1`; destination: `172.18.0.2:2222`.
- Addresses describe this test and may change after container recreation.

### Persistence validation
- Recreated the Cowrie container using `--force-recreate`.
- Confirmed all 15 original session events remained available.
- Confirmed the four recorded commands retained their original order.
- Result: PASS.

### Implementation notes
- The initial localhost port mapping was requested but not applied by Docker.
  It was removed; testing proceeded through the container IP.
- The image does not include `tail`; logs were inspected using its Python runtime.
- These events represent controlled local testing, not real attacker activity.

### Next steps
- Export a sanitized sample of test events for the repository.
- Prepare log ingestion into the SOC component.

## 2026-10-27 — OpenSearch SOC backend validated

### Deployment
- Deployed OpenSearch 3.9.0 as a single-node cluster.
- Pinned image:
  `opensearchproject/opensearch@sha256:3b55f6b6249cfdb92b52ee59adc8a266203ba9ef9f5d82544fad6f1af2f3609e`
- Compose file: `docker/compose.soc.yaml`.
- Compose project and cluster name: `threatwatch-soc`.
- Connected only to the existing internal SOC network.
- No host ports published.
- Persistent data stored in a named Docker volume.
- Configured 1 GiB Java heap, 3 GiB container memory limit,
  and a limit of two CPU cores.
- Admin credentials stored in an ignored local file with restricted permissions.

### Validation
- Unauthenticated HTTPS request rejected with HTTP 401.
- Authenticated HTTPS requests succeeded.
- API reported version 3.9.0 and cluster `threatwatch-soc`.
- Cluster health: green; one node; five active primary shards;
  zero unassigned shards; no timeout.
- Cowrie event ingestion has not yet been configured.

### TLS limitation
- The deployment currently uses bundled demo certificates.
- The initial API test bypassed certificate verification.
- Certificate trust and hostname validation remain to be configured
  for permanent collector integration.

### Next step
- Configure Fluent Bit to read Cowrie logs through a read-only volume
  mount and send events to OpenSearch over the SOC network.

## 2026-10-28 — Cowrie ingestion pipeline validated

### Collector
- Deployed Fluent Bit 4.2.3 with a pinned image:
  `cr.fluentbit.io/fluent/fluent-bit@sha256:a5761fa961cb22dd0875883a4d446b1acd99d4935d77358aa9f50ee177e44fe2`
- Compose file: `docker/compose.collector.yaml`.
- Collector connected only to the internal SOC network.
- Cowrie runtime volume mounted read-only.
- Separate persistent volume stores file offsets and buffered events.
- Parsed the original Cowrie timestamps.
- Removed password and message fields before forwarding.
- Used dedicated ingestion credentials with index permissions scoped
  to `cowrie-*`; verified that security role administration is denied.

### TLS
- Added the internal OpenSearch alias `node-0.example.com`.
- Configured CA trust and hostname verification in Fluent Bit.
- Verified the server certificate chain and hostname.
- Bundled demo certificates remain a local-lab limitation.

### End-to-end validation
- Index: `cowrie-2026.10.27`.
- Original session: `49d0d48e1d90`.
- All 15 session events indexed.
- Command sequence preserved: whoami, pwd, uname -a, exit.
- Connection, successful authentication, recording closure,
  and session closure events confirmed.
- Password and message fields absent from the indexed test session.
- Original event date retained in @timestamp.
- Validation query used verified HTTPS.
- Index health observed as yellow; replica allocation remains to review.

### Remaining validation
- Generate a new SSH session and verify live ingestion.
- Recreate the collector and check offset persistence and duplicates.
- Configure index templates and retention.
- Deploy OpenSearch Dashboards.

## 2026-10-28 — Live ingestion and collector recreation validated

### New-event ingestion
- Generated a new controlled SSH session after collector deployment.
- Marker command: `echo TWL-LIVE-20261028-01`.
- Session: `223e941b1dbd`.
- Confirmed automatic ingestion into `cowrie-2026.10.28`.
- Confirmed 15 session events and the command sequence:
  marker command, whoami, id, exit.
- Confirmed connection, authentication, recording closure,
  and session closure events.
- Verified password and message fields were absent.
- Queries used certificate and hostname verification.

### Collector recreation
- Recreated Fluent Bit with `--force-recreate`, preserving its state volume.
- Repeated the session query after startup.
- Session remained at 15 indexed events with exactly one marker occurrence.
- No duplication observed for this session during controlled recreation.

### Validation scope
- These checks cover controlled local ingestion and collector recreation.
- Abrupt termination, extended backend outages, and delivery guarantees
  under failure conditions have not yet been validated.

## 2026-10-28 — Versioned Cowrie schema and migration validated

### Schema
- Installed template `twl-cowrie-v1` for `cowrie-v1-*`.
- Template source: `config/opensearch/cowrie-v1-template.json`.
- Explicit mappings include date timestamps, IP addresses, numeric ports
  and duration, keyword identifiers, and searchable command text.
- Configured one primary shard and zero replicas for this single-node lab.
- Adjusted the two legacy indices to zero replicas.

### Migration
- Stopped the collector before copying the historical events.
- Copied 30 documents into two v1 indices.
- Verified document IDs and full source content against the originals.
- Confirmed destination field types.
- Preserved the original indices.
- Changed Fluent Bit's Logstash_Prefix to `cowrie-v1`.
- Restarted the collector with its existing state volume.

### Post-migration ingestion
- Generated marker: `echo TWL-SCHEMA-V1-20261028-01`.
- Session: `6d5e4f3a5849`.
- Confirmed 15 new session events in `cowrie-v1-2026.10.28`.
- Confirmed expected commands and session lifecycle events.
- Confirmed password and message fields were excluded.
- Verified v1 indices were green.

### Validated document counts
- cowrie-2026.10.27: 15
- cowrie-2026.10.28: 15
- cowrie-v1-2026.10.27: 15
- cowrie-v1-2026.10.28: 30

### Query conventions
- Use `cowrie-v1-*` for current analysis and dashboards.
- Use exact-match queries on `session` and `eventid` directly.
- Use `input.keyword` for exact command matching.
- Legacy indices remain as migration copies; searching `cowrie-*`
  includes both legacy and v1 documents and can double-count events.
- Zero replicas provides no redundancy between nodes.

### Next steps
- Deploy OpenSearch Dashboards.
- Configure index retention.

## 2026-10-28 — OpenSearch Dashboards validated

### Deployment
- Deployed OpenSearch Dashboards 3.9.0 with pinned image:
  `opensearchproject/opensearch-dashboards@sha256:256d4cea5928868ac09bca642a0ac8285a2b7e4b7fdd45c4ec06e75a5cf3184c`
- Connected only to the internal SOC network, without published host ports.
- Configured a 1536 MiB container limit and 768 MiB Node.js old-space limit.
- Backend connection uses full certificate and hostname verification.
- Browser access currently uses HTTP over the local Docker bridge.

### Service credentials
- Replaced the default kibanaserver password with a generated password.
- Applied only the internalusers configuration with securityadmin.sh.
- Verified that admin, twl_ingest, and kibanaserver still authenticate
  with their expected roles.
- Confirmed the default kibanaserver password is rejected.
- Credentials and security configuration copies remain excluded from Git.

### Security tooling issue
- securityadmin.sh rejected the documented -nrhn option.
- Its backup operation failed while deserializing configuration.
- Retrieved the active internalusers document using the admin certificate.
- Decoded its Base64 JSON representation and preserved all accounts.
- Verified only the kibanaserver hash changed before applying the file.
- Full security configuration backup and restore remain unvalidated.

### UI validation
- Created index pattern `cowrie-v1-*` with @timestamp as time field.
- Discover displayed 45 events across the test period.
- Filtering session `6d5e4f3a5849` returned 15 events.
- Saved objects currently reside in OpenSearch; export to Git is pending.

### Next step
- Build and export the first Cowrie overview dashboard.

## 2026-10-28 — Cowrie Overview dashboard exported

- Created four metrics, two charts, a command table, and a saved event search.
- Validated the baseline: 45 events, 3 sessions, 3 successful logins,
  and 12 recorded commands.
- Session filtering produced 15 events, 1 session, 1 successful login,
  and 4 commands; clearing the filter restored the baseline.
- Exported the dashboard with related objects.
- Validated 10 objects and complete declared references.
- Confirmed current local service passwords were absent from the export.
- Added import instructions and validation scope in dashboards/README.md.
- Import/restoration testing remains pending.

## 2026-10-29 — Dashboard import validated

- Imported the 10 exported saved objects into admin's Private tenant.
- Dashboard panels loaded without errors.
- Confirmed baseline counts: 45 events, 3 sessions, 3 successful logins,
  and 12 recorded commands.
- Filtering session 6d5e4f3a5849 returned 15 events, 1 session,
  1 successful login, and 4 commands.
- Cleared the session filter after validation.
- Test validates saved object recovery against existing indexed events.
- Indexed event backup and restoration remain untested.

## 2026-10-29 — Retention and snapshot recovery validated

- Validated automatic ISM deletion using an empty disposable index.
- Confirmed all 45 Cowrie v1 events remained intact.
- Added persistent snapshot storage and configured path.repo.
- Set replicas to zero on the existing ISM configuration and history
  indices using the admin TLS certificate; cluster returned to green.
- Future ISM history index replica configuration remains pending.
- Registered and verified repository twl-local-snapshots.
- Created snapshot cowrie-v1-baseline-20261029: 2 successful shards,
  no failures, global state excluded.
- Restored both indices under twl-restore-check-* names.
- Validated 45 restored documents, including 15 for the selected session.
- Original indices retained their 45 documents.
- Applied twl-cowrie-retention-30d to both existing Cowrie v1 indices.
- Policy includes automatic attachment to new cowrie-v1-* indices.
- Retention uses index creation age, not individual event timestamps.
- Snapshot storage is local to the same host, not an off-host backup.
- Thirty-day expiry and automatic attachment to a new Cowrie index
  have not yet been observed.

## 2026-10-29 — Retention validation completed

- Created an empty cowrie-v1-retention-check-20261029 index.
- Confirmed automatic attachment of twl-cowrie-retention-30d,
  with enabled=true, without manual association.
- Deleted the attachment-test index and both restored test indices.
- Deleted the disposable one-minute ISM policy.
- Final checks: 45 original Cowrie v1 events, green cluster,
  zero unassigned shards, baseline snapshot still in SUCCESS state.
- Thirty-day expiry remains unobserved; automatic deletion was tested
  separately using the disposable one-minute policy.

## 2026-10-30 — First detection validated

- Implemented TWL-DET-001 for exact Cowrie discovery command matches.
- Validated historical results and new positive/negative sessions.
- Validated negative and positive monitor dry runs.
- Confirmed manual alert creation, acknowledgement and completion.
- Enabled the one-minute schedule with a five-minute event-time lookback.
- Confirmed scheduled alert creation and completion without manual execution.
- Saved a portable definition, deployment instructions and validation evidence.
- Portable definition starts disabled; the validated live monitor remains enabled.
- No external notification actions configured.

## 2026-10-30 — Collector downtime recovery validated

- Stopped Fluent Bit gracefully while Cowrie and OpenSearch remained running.
- Generated session b2ab228bd726 during collector downtime.
- Confirmed its marker was absent from OpenSearch before collector restart.
- After restart, confirmed one indexed marker and all 14 session events.
- Source and indexed event-type counts matched.
- Global document count increased from 121 to 135.
- No loss or duplication observed by these counts in this test.
- Added procedure, evidence and validation limits in docs/ingestion-recovery.md.

## 2026-10-30 — Future ISM history replica configuration

- Applied persistent cluster setting:
  plugins.index_state_management.history.number_of_replicas = 0
- Confirmed the stored persistent value through the cluster settings API.
- Saved the request body in:
  docker/opensearch/settings/single-node-ism-history.json
- Apply that file as the body of PUT _cluster/settings during fresh setup.
- Setting is intended for this single-node laboratory.
- Verification on the next automatically created history index remains pending.

## 2026-10-31 — Fresh-installation procedure drafted

- Added an end-to-end installation draft with explicit acceptance checks.
- Added a fresh-install helper for the reserved Dashboards service password.
- Added an ingestion bootstrap helper with a separate check-only mode.
- Syntax checks passed for both helpers.
- Check-only execution passed against the established lab:
  three accounts authenticated, ingestion security administration denied,
  and default kibanaserver password rejected.
- No account mutations were performed during this documentation work.
- Fresh-install mutation paths, synthetic Cowrie credential setup and
  complete isolated installation remain unvalidated.


## 2026-11-03 — Bootstrap safeguards and installation documentation corrected

- Replaced Dashboards bootstrap assertions with explicit checks that remain
  active under Python optimization, including pre/post-application queries.
- Ingestion bootstrap now requires the user, role and role mapping to be
  absent before the first PUT; lookup failures stop the operation.
- Isolated standard-library tests simulated Docker, HTTP and local files.
  Seven tests passed in each previously completed execution: normal Python,
  `python3 -O`, and `PYTHONOPTIMIZE=2`. These results do not establish real
  service integration; no code tests were repeated for this documentation change.
- Separated the reusable snapshot/restore procedure from the original
  45-event recovery evidence. New installations select their own indices,
  snapshot and restored names, and compare their own recorded counts.
- Documented a loopback-only SSH tunnel from the physical host to the
  Dashboards container through the VM, with current addresses checked first
  and the browser running on the physical host. No Docker ports are published.
- Corrected the dashboard recovery status and documented bootstrap
  concurrency and partial-failure limitations.
- Real bootstrap integration, VM tunnel verification and complete isolated
  fresh-install acceptance remain pending. No services were contacted during
  these documentation corrections.


## 2026-11-04 — Separate installation VM: user-reported validation

### Evidence source and scope
- Environment: `twl-validation`, separate from the original laboratory on
  `Ubuntu-Latitude-3440`; repository commit used: `b1837ec`.
- The following evidence was reported by the user on 2026-11-04. It was not
  independently re-executed during this documentation update; no services
  were contacted, credentials read or bootstraps executed.
- Earlier original-lab tests remain historical evidence for that environment
  and do not establish acceptance of this VM installation.

### Bootstrap, configuration and access
- Both bootstrap helpers completed successfully with `--apply-fresh-install`.
- Authentication of `admin`, `kibanaserver` and `twl_ingest` validated over HTTPS.
- The ingestion account was denied access to role administration.
- The default `kibanaserver` password was rejected.
- Cowrie template and retention policy applied, together with the persistent
  zero-replica setting for future ISM history indices.
- Local CA certificate confirmed identical to OpenSearch's CA certificate.
- All four services started: OpenSearch, Cowrie, Fluent Bit and Dashboards.
- SSH tunnel bound only to `127.0.0.1` and Dashboards login validated.

### Indexed session and retention association
- Session: `6c489aa826b2`; marker: `TWL-VM-VALIDATION-20261104-01`.
- Index: `cowrie-v1-2026.11.04`.
- Indexed counts: 16 events, one login and five commands; exactly one
  document contained the marker.
- A search for fields `password` or `message` in this session returned
  zero results.
- Field types confirmed; index has one shard and zero replicas.
- `twl-cowrie-retention-30d` associated automatically, enabled in state
  `retain`, without failures.

### Dashboard
- Imported ten dashboard objects into the Private tenant.
- Filtering by the validation session showed 16 events, one session,
  one login and five commands, with no panel errors.

### Pending checks and limits
- Monitor validation and scheduled alert creation/completion, snapshot/restore
  and the remaining installation acceptance criteria are still pending.
- Comparison of indexed events with source logs has not been validated in
  the VM; indexed counts alone do not establish source/index equivalence.
- Deletion after 30 days has not been validated in the VM.
- The persistent setting was applied, but creation of a new ISM history index
  with zero replicas has not been validated in the VM.
- This is partial fresh-installation validation, not complete acceptance.

## 2026-11-06 — Separate installation VM: user-reported alerting and recovery validation

### Evidence source and scope
- Environment: `twl-validation`, separate from the original laboratory on
  `Ubuntu-Latitude-3440`.
- The following evidence was reported by the user on 2026-11-06; it was not
  independently re-executed during this documentation update. No VM or
  services were contacted and no credentials were read.
- These results update the VM checks left pending on 2026-11-04. They are
  separate from the original-lab alerting and 45-event recovery tests.

### Cluster and scheduled alerting
- After correcting the replica setting on `.opendistro-ism-config`, the
  cluster returned to green with zero unassigned shards.
- TWL-DET-001 was enabled in the VM; monitor ID: `UjbwsKEBFKJs6xJMsRji`.
- The negative marker was indexed once, with no alert observed.
- The positive session generated a scheduled alert at 13:13. The alert
  automatically changed from Active to Completed.

### Snapshot, restore and cleanup
- Snapshot `twl-local-snapshots/cowrie-v1-vm-validation-20261106` finished
  in SUCCESS.
- Snapshot and restore each had two successful shards and zero failures.
- Both restored indices matched their respective originals: 16 and 30
  documents.
- Session `6c489aa826b2` had 16 events and one occurrence of marker
  `TWL-VM-VALIDATION-20261104-01` in both the original and the restored copy.
- The test copies were removed. Original indices and the snapshot were
  preserved.
- Matching indexed counts support this recovery test; they do not establish
  document-by-document identity or equivalence with source logs.

### Next step and remaining limits
- Review the installation acceptance criteria still open, using section 13
  of `docs/installation.md` and the dated VM evidence. Full installation
  acceptance has not yet been established.
- Comparison of session `6c489aa826b2` with source logs remains unconfirmed.
- Creation of a new ISM history index with zero replicas remains unconfirmed;
  correcting `.opendistro-ism-config` does not validate that separate check.
- Deletion after 30 days remains unvalidated in the VM.

### Additional user-reported VM evidence and acceptance review
- Session `6c489aa826b2` has 16 events in rotated source log
  `cowrie.json.2026-11-04`. Counts for all ten event types match OpenSearch,
  including five command events. This was a comparison of counts by event
  type, without field-by-field comparison; it does not prove exactly-once
  delivery or full document identity.
- `.opendistro-ism-managed-index-history-2026.11.04-1` was created at
  `2026-11-04T16:45:28.032Z`, after the persistent configuration, and was
  observed with one primary shard and zero replicas.
- These user-reported checks close the source-count and new ISM history
  replica checks for `twl-validation`, superseding their pending status above.
  They were not re-executed during this local documentation update and do
  not change the validation status of the original laboratory.

### Acceptance closure — additional user-reported VM evidence
- Git 2.53.0, Python 3.14.4 and OpenSSH 10.2p1 were verified in
  `twl-validation`.
- All four containers were running and each returned
  `HostConfig.PortBindings={}`, confirming no published service ports.
- `bootstrap_ingestion.py --check-only` was executed in the VM on
  2026-11-04. It confirmed HTTPS authentication for `admin`, `kibanaserver`
  and `twl_ingest`, denial of role administration for `twl_ingest`, and
  rejection of the default `kibanaserver` password. No password values are
  recorded here.
- Section 12's UserDB procedure was validated after restarting Cowrie.
  The `twltest` login and marker `TWL-USERDB-20261106-01` were indexed in
  session `5629d1145f48`, index `cowrie-v1-2026.11.06`.
- These user-reported results close the remaining acceptance gaps for the
  separate VM, superseding the earlier pending statuses. They were not
  re-executed here; no VM or services were contacted or credentials read.

The following updated review covers every criterion in section 13 of
`docs/installation.md`. Satisfied means supported by recorded VM evidence,
not independently retested here. Original-lab evidence is not substituted.

| Acceptance criterion | Recorded evidence in twl-validation | Status / remaining verification |
|---|---|---|
| Repository commit and host/tool versions | Baseline `b1837ec`; Ubuntu Server 26.04.1 LTS; Docker 29.9.2; Compose v5.6.1; Git 2.53.0; Python 3.14.4; OpenSSH 10.2p1. | Satisfied within the tested scope. |
| Internal networks and absence of published service ports | Both required internal networks created and inspected; loopback-only SSH tunnel validated; all four running containers returned `HostConfig.PortBindings={}`. | Satisfied within the tested scope. |
| Account verification using `bootstrap_ingestion.py --check-only` | Explicit VM execution on 2026-11-04: three HTTPS authentications passed, ingestion role administration denied and default service password rejected. | Satisfied within the tested scope. |
| Startup and connectivity of all four services | All four started; HTTPS access, Cowrie source events, automatic ingestion and Dashboards login/session panels verified. | Satisfied for the reported tests; connectivity is supported by the functional pipeline evidence, not container status alone. |
| New-session ingestion, mappings, filtering and retention association | Session `6c489aa826b2`: 16 events, five commands, one marker; ten source event-type counts match; field types checked; no `password`/`message`; automatic retention association enabled in `retain`, without failures. | Satisfied within the tested session and count-comparison scope. No field-by-field comparison. |
| Dashboard import and session investigation | Ten objects in Private tenant; session filter shows 16 events, one session, one login and five commands without panel errors (2026-11-04). | Satisfied. |
| Scheduled alert creation and completion | Monitor `UjbwsKEBFKJs6xJMsRji` enabled; positive scheduled alert at 13:13 automatically changed from Active to Completed; negative marker indexed once with no alert observed (2026-11-06). | Satisfied for the reported lifecycle. |
| New snapshot and restore under separate index names | `twl-local-snapshots/cowrie-v1-vm-validation-20261106`: SUCCESS; snapshot and restore each two successful shards, zero failures; separate copies matched 16/30 documents and session 16/one marker; only copies removed. | Satisfied by reported results; exact restored index names are not recorded. Counts do not establish document identity. |

- Section 13's additional replica investigation is supported by the green
  cluster with zero unassigned shards after the ISM configuration correction,
  and the new history index's one primary shard and zero replicas above.
- All eight section 13 criteria are satisfied within the tested scope;
  installation acceptance for `twl-validation` is closed on the reported
  evidence. Section 12's UserDB/restart validation is also recorded above.
- Next v1 steps: investigate a controlled session and complete the final
  documentation, including alignment of installation-guide status text
  with the accepted VM evidence.
- Thirty-day deletion remains unobserved in the VM; it is a retention limit,
  not an additional explicit section 13 acceptance test. The original lab's
  one-minute deletion and collector interruption tests remain separate.
- Some validation-status text in `docs/installation.md` predates the reported
  successful VM bootstraps and tunnel. That file is unchanged in this update;
  acceptance is closed for this VM within the tested scope, without extending
  the results to other environments or untested failure scenarios.
