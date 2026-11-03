# Backup, recovery and retention

## Scope

- OpenSearch version validated: 3.9.0.
- Retention policy: `twl-cowrie-retention-30d`.
- Policy source: `docker/opensearch/policies/cowrie-retention-30d.json`.
- Managed pattern: `cowrie-v1-*`.
- Indices become eligible for deletion 30 days after index creation.
- Deletion runs asynchronously through ISM.
- This is index-age retention, not per-event timestamp retention.
- Legacy `cowrie-2026.*` indices are outside this policy.

## Snapshot storage

Compose mounts the named volume `opensearch_snapshots` at
`/mnt/snapshots` and sets `path.repo` to that directory.

The volume must be writable by the container's `opensearch` user.
For initial setup, run from the project root before starting the service:

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml \
  run --rm --no-deps --user 0 --entrypoint sh opensearch \
  -c 'chown opensearch:opensearch /mnt/snapshots && chmod 750 /mnt/snapshots'
```

Snapshots reside on the same host as the cluster. They support recovery
from index deletion but do not protect against host or disk failure.
Do not remove the snapshot volume with `docker compose down -v`.

## Repository registration

Run in OpenSearch Dashboards Dev Tools:

```http
PUT _snapshot/twl-local-snapshots
{
  "type": "fs",
  "settings": {
    "location": "/mnt/snapshots",
    "compress": true
  }
}
```

Verify access:

```http
POST _snapshot/twl-local-snapshots/_verify
```

## Reusable snapshot and restore procedure

Run the following requests in Dashboards Dev Tools on the installation
being tested. Tokens in uppercase are placeholders: replace them before
submitting requests. Do not use the historical dates or session below as
inputs for a new installation.

### Select existing indices and record counts

List the current Cowrie v1 indices:

```http
GET _cat/indices/cowrie-v1-*?format=json&h=index,status
```

Choose the existing open indices containing the validation session. Record
an explicit comma-separated list as SELECTED_INDICES; do not include
restored test indices. If no indices exist, complete ingestion first.
Record each selected index's count and the combined count:

```http
GET SELECTED_INDEX/_count
GET SELECTED_INDICES/_count
```

For a reproducible comparison, use indices that will receive no further
writes during the test, or arrange a controlled pause in event generation
and wait for ingestion to finish. Keep the source indices unchanged until
the snapshot, restore and count comparisons are complete. If writes occur,
record that limitation rather than claiming equal counts validate recovery.

Optionally record a session ID from this installation and its count with
a `term` query on `session`; use that same query on the restored indices.

### Create a new snapshot

Inspect existing snapshot names:

```http
GET _snapshot/twl-local-snapshots/_all
```

Choose a new lowercase name, for example `install-check-` followed by the
current date and a unique run suffix. Replace NEW_SNAPSHOT_NAME below with
that name and SELECTED_INDICES with the explicit list recorded above.

```http
PUT _snapshot/twl-local-snapshots/NEW_SNAPSHOT_NAME?wait_for_completion=true
{
  "indices": "SELECTED_INDICES",
  "ignore_unavailable": false,
  "include_global_state": false,
  "partial": false
}
```

Require `state: SUCCESS` and zero failed shards. Record the snapshot name
and the exact indices included.

### Restore without replacing source indices

Choose a new lowercase prefix outside `cowrie-v1-*`, such as
`twl-restore-check-` followed by a unique run suffix and a trailing hyphen.
Replace NEW_RESTORE_PREFIX below with that prefix. Inspect existing indices
and ensure every derived target name is absent; choose another prefix if
there is a collision. Do not delete or close source indices to make room.

```http
GET _cat/indices?format=json&h=index,status
```

```http
POST _snapshot/twl-local-snapshots/NEW_SNAPSHOT_NAME/_restore?wait_for_completion=true
{
  "indices": "SELECTED_INDICES",
  "include_global_state": false,
  "include_aliases": false,
  "rename_pattern": "^cowrie-v1-(.+)$",
  "rename_replacement": "NEW_RESTORE_PREFIX$1"
}
```

Require zero failed recovery shards and successful recovery of all selected
indices. These restored names are outside both the dashboard index pattern
and the Cowrie retention policy pattern.

### Compare this installation's counts

Map each source name `cowrie-v1-SUFFIX` to `NEW_RESTORE_PREFIXSUFFIX`.
Replace RESTORED_INDEX and RESTORED_INDICES with the resulting exact names:

```http
GET RESTORED_INDEX/_count
GET RESTORED_INDICES/_count
GET SELECTED_INDICES/_count
```

Compare each restored index and the combined total with the source counts
recorded before the snapshot. Verify that the source counts remain unchanged.
If a session check was recorded, compare its source and restored counts too.
Record the actual counts and any mismatch; neither 45 documents nor any
historical session ID is an acceptance requirement for a new installation.
Matching counts support this recovery test but do not prove document-by-document
identity or recovery of cluster/security configuration.

## Validated recovery baseline — 2026-10-29

Historical evidence from the original laboratory only; these are not inputs
for the reusable procedure above. The snapshot was named
`cowrie-v1-baseline-20261029` and selected `cowrie-v1-2026.10.27` and
`cowrie-v1-2026.10.28`. Clean-installation recovery remains pending.

- Snapshot: 2 successful shards, zero failures.
- Restored index for 2026-10-27: 15 documents.
- Restored index for 2026-10-28: 30 documents.
- Total restored: 45 documents.
- Session `6d5e4f3a5849`: 15 restored documents.
- Original indices: 45 documents after restoration.

Checks:

```http
GET twl-restore-check-*/_count
```

```http
GET twl-restore-check-*/_count
{
  "query": {
    "term": {
      "session": "6d5e4f3a5849"
    }
  }
}
```

```http
GET cowrie-v1-*/_count
```

## Retention deployment

Create the policy using its source JSON as the request body:

```http
PUT _plugins/_ism/policies/twl-cowrie-retention-30d
```

The policy's `ism_template` targets newly created `cowrie-v1-*` indices.
If existing indices need association, use the explicit SELECTED_INDICES
list from the installation under test:

```http
POST _plugins/_ism/add/SELECTED_INDICES
{
  "policy_id": "twl-cowrie-retention-30d"
}
```

Inspect applied policies:

```http
GET _plugins/_ism/explain/cowrie-v1-*?show_policy=true
```

If a policy or association already exists, inspect it before proceeding.
Policy updates require the appropriate version parameters; repeated
creation or association requests are not an update procedure.

## Validation limits and pending work

- Automatic deletion validated with a separate one-minute test policy.
- Production policy association confirmed on both existing v1 indices.
- Thirty-day expiry has not yet been observed.
- Automatic policy attachment validated using a new empty cowrie-v1-* index.
- Snapshot scheduling and off-host copies are not configured.
- Full cluster and security configuration recovery remain untested.
- Existing ISM configuration/history indices use zero replicas.
- Future ISM history indices are configured for zero replicas through
  a persistent cluster setting; creation with this setting remains
  to be observed.
- Removed the disposable restored indices, attachment-test index,
  and one-minute test policy after validation.
