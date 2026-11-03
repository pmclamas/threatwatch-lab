# Codex handoff

Last updated: 2026-11-03.

## Code baseline
- Committed runtime code and installation draft baseline: commit 1e631ae.
- The corrections described below are local changes, not yet committed or
  confirmed transferred to the VM.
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
- Shutdown instructions were provided at session end.
  Current VM/container state must be checked before continuing.
- Execution of the two fresh-install bootstrap helpers is NOT confirmed.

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
- Real bootstrap integration, the SSH tunnel and complete fresh-installation
  validation in the VM remain pending. Execution of either bootstrap in the
  VM is still NOT confirmed. Original-lab results do not validate the VM.

## Immediate next work
- Save the corrected local changes in Git when explicitly requested; no commit
  or push has been performed during this work. Keep the repository private.
- Transfer the corrected version to the separate validation VM and verify
  the commit there before resuming installation.
- Explicitly configure VM access, verify its current address and service state,
  then resume account setup and installation validation in controlled steps.
- Validate real bootstrap execution, the SSH tunnel and all installation
  acceptance checks, recording actual results before claiming completion.
- Do not run fresh-install bootstraps against the original laboratory on
  Ubuntu-Latitude-3440. The target for installation validation is twl-validation.

## Remaining v1 work
- Validate and correct the complete fresh-installation procedure.
- Consolidate architecture and interview demonstration evidence.
- Document justified MITRE ATT&CK mappings.
- Review secrets/history and choose a license before publication.

Public honeypot deployment and AI enrichment are outside the current v1 scope.
