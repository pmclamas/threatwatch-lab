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

## Create a snapshot

Use a new snapshot name for each backup. This example records the
validated demonstration baseline:

```http
PUT _snapshot/twl-local-snapshots/cowrie-v1-baseline-20261029?wait_for_completion=true
{
  "indices": "cowrie-v1-2026.10.27,cowrie-v1-2026.10.28",
  "ignore_unavailable": false,
  "include_global_state": false,
  "partial": false
}
```

Require `state: SUCCESS` and zero failed shards.

## Restore without replacing the source indices

The following target names must not already exist as open indices.
Review existing targets before repeating this operation.

```http
POST _snapshot/twl-local-snapshots/cowrie-v1-baseline-20261029/_restore?wait_for_completion=true
{
  "indices": "cowrie-v1-2026.10.27,cowrie-v1-2026.10.28",
  "include_global_state": false,
  "include_aliases": false,
  "rename_pattern": "^cowrie-v1-(.+)$",
  "rename_replacement": "twl-restore-check-$1"
}
```

These restored names are outside both the dashboard index pattern
and the Cowrie retention policy pattern.

## Validated recovery baseline — 2026-10-29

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
Associate existing indices explicitly:

```http
POST _plugins/_ism/add/cowrie-v1-2026.10.27,cowrie-v1-2026.10.28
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
