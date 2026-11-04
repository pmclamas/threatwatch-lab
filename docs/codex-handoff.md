# Codex handoff

Last updated: 2026-11-04.

## Code baseline
- Installation-validation baseline reported by the user on twl-validation:
  commit b1837ec.
- The 2026-11-03 corrections below are historical development evidence;
  the VM results reported on 2026-11-04 are recorded separately below.
- Repository: pmclamas/threatwatch-lab, private.
- Physical-host checkout: ~/Projects/threatwatch-lab.
- VM checkout was transferred using a Git bundle.
- VM branch main tracks origin/main; origin points to the local bundle.
- This new CLI session does not inherit the previous ChatGPT conversation.

## Original lab: validated capabilities
- Cowrie -> Fluent Bit -> OpenSearch ingestion.
- Verified HTTPS for collector/backend and Dashboards/backend connections.
- Restricted ingestion account and separate Dashboards service account.
- Dashboard export/import.
- Thirty-day retention configuration and automatic policy attachment.
- Automatic deletion tested separately with a one-minute disposable policy.
- Snapshot and restore of the original 45-event baseline.
- TWL-DET-001 positive/negative tests and manual/scheduled alert lifecycle.
- Collector downtime recovery: 14 source events and matching indexed counts.
- These are controlled lab tests, not observed real-world attacks.

## Separate installation-validation VM
- Libvirt domain: twl-install-validation.
- Guest hostname: twl-validation.
- Ubuntu Server 26.04.1 LTS.
- Configured resources: 8 GiB RAM, 4 vCPU, 50 GiB virtual disk.
- Last observed IP: 192.168.122.40; verify after startup.
- Docker 29.9.2 and Compose v5.6.1 validated.
- vm.max_map_count observed as 1048576.
- Both required internal Docker networks created and inspected.
- Three VM-specific credential files generated with mode 0600.
- Snapshot volume permissions prepared.
- OpenSearch started and verified over HTTPS:
  cluster threatwatch-soc, green, one node, zero unassigned shards.
- Current VM/container state must be checked before any future operational work.
- See the dated user-reported validation evidence below for bootstrap execution
  and subsequent installation checks; earlier preparation is not full acceptance.

## Local corrections and validation completed
- Corrected scripts/bootstrap_dashboards_user.py: explicit safeguards replace
  assertions and keep pre/post-application queries active under Python optimization.
- Corrected scripts/bootstrap_ingestion.py: user, role and role mapping must
  all be absent before the first PUT; lookup errors stop application.
- Added isolated standard-library tests in tests/test_bootstrap.py, simulating
  Docker, HTTP responses and local files without contacting real services.
- Seven tests passed in each execution mode: normal Python, python3 -O,
  and PYTHONOPTIMIZE=2. These are isolated tests, not real integration evidence.
- Completed corrections to docs/installation.md, docs/backup-and-retention.md,
  dashboards/README.md and docs/development-log.md: reusable snapshot/restore
  steps, separation of historical evidence, loopback-only SSH tunnel instructions,
  current bootstrap requirements, concurrency and partial-failure limitations.
- Final static review found no new concrete problems.
- git diff --check completed without errors.
- At the 2026-11-03 checkpoint, real bootstrap integration and the SSH tunnel
  were still pending; the 2026-11-04 report below supersedes that status.
  Complete fresh-installation acceptance remains pending. Original-lab results
  do not validate the VM.

## 2026-11-04 — User-reported VM validation evidence
- Environment: twl-validation, using commit b1837ec. These results were
  reported by the user, not independently re-executed during this documentation
  update. No services were contacted, credentials read or bootstraps executed.
- Both bootstrap helpers completed successfully with --apply-fresh-install.
- admin, kibanaserver and twl_ingest authentication validated over HTTPS;
  ingestion account access to role administration denied; default kibanaserver
  password rejected.
- Cowrie template, retention policy and persistent zero-replica configuration
  for future ISM history indices applied. The local CA certificate was confirmed
  identical to OpenSearch's CA certificate.
- All four services started: OpenSearch, Cowrie, Fluent Bit and Dashboards.
- SSH tunnel bound only to 127.0.0.1 and Dashboards login validated.
- Cowrie session `6c489aa826b2`, marker `TWL-VM-VALIDATION-20261104-01`,
  indexed in `cowrie-v1-2026.11.04`: 16 events, one login, five commands
  and exactly one document containing the marker.
- A search for fields `password` or `message` in that session returned zero
  results. Field types confirmed; index has one shard and zero replicas.
- Policy `twl-cowrie-retention-30d` attached automatically, enabled in state
  `retain`, without failures.
- Ten dashboard objects imported into the Private tenant. Filtering the
  dashboard by this session showed 16 events, one session, one login and
  five commands, with no panel errors.
- These VM results are separate from the original-lab historical tests above.
  Comparison with source logs, deletion after 30 days and creation of a new
  ISM history index with zero replicas have NOT been validated in the VM.

## Immediate next work
- Continue installation acceptance in twl-validation: validate the monitor
  and scheduled alert creation/completion, snapshot/restore and the remaining
  installation acceptance criteria. Do not mark the full installation validated.
- Source-log comparison, thirty-day deletion and zero replicas on a newly
  created ISM history index remain unverified in the VM.
- Before operational work, explicitly configure VM access and verify its
  current address and service state. No VM access was used for this update.
- Do not run fresh-install bootstraps against the original laboratory on
  Ubuntu-Latitude-3440. The target for installation validation is twl-validation.
- Keep the repository private; no commit or push was performed during this
  documentation update.

## Remaining v1 work
- Validate and correct the complete fresh-installation procedure.
- Consolidate architecture and interview demonstration evidence.
- Document justified MITRE ATT&CK mappings.
- Review secrets/history and choose a license before publication.

Public honeypot deployment and AI enrichment are outside the current v1 scope.
