# Installation guide

## Validation status

Draft end-to-end installation procedure assembled from the working lab.

The account verification helper passed against the existing deployment.
The complete sequence, fresh-install mutation paths and explicit synthetic
Cowrie credential setup have not yet been tested in a clean environment.

Do not treat this document as a validated clean-installation runbook until
the acceptance checks at the end have been completed.

## Scope and prerequisites

Target environment: a Linux Docker host with local browser access, or an
Ubuntu Server VM reached through explicitly configured SSH from the physical
host (see section 11).

Development host: Intel Core i5-1235U, 16 GB RAM and Ubuntu.
This describes the tested host, not a measured minimum requirement.

Required tools:

- Docker Engine and Docker Compose.
- Git.
- Python 3.
- OpenSSH client.

Images are pinned by digest in the Compose files.
Internet access is needed to obtain the repository and container images.

No services should be exposed publicly during installation.

## 1. Obtain the project

```bash
git clone https://github.com/pmclamas/threatwatch-lab.git
cd threatwatch-lab
```

Check the tools:

```bash
sudo docker version
sudo docker compose version
git --version
python3 --version
ssh -V
```

Inspect the OpenSearch host setting:

```bash
sysctl vm.max_map_count
```

The development host uses 1048576. If a new host needs adjustment:

```bash
sudo sysctl -w vm.max_map_count=1048576
```

That command changes the running system only. To persist the value,
review the host's existing sysctl configuration and add
`vm.max_map_count=1048576` to an appropriate file under `/etc/sysctl.d/`.

## 2. Prepare internal Docker networks

The Compose files reference existing networks and do not create them.

Inspect each network first:

```bash
sudo docker network inspect threatwatch-lab_honeypot_net
sudo docker network inspect threatwatch-lab_soc_net
```

Only when the corresponding network does not exist, create it:

```bash
sudo docker network create --driver bridge --internal \
  threatwatch-lab_honeypot_net
```

```bash
sudo docker network create --driver bridge --internal \
  threatwatch-lab_soc_net
```

Verify the configuration:

```bash
sudo docker network inspect \
  threatwatch-lab_honeypot_net threatwatch-lab_soc_net \
  --format '{{.Name}} driver={{.Driver}} internal={{.Internal}}'
```

Require `driver=bridge` and `internal=true` for both.
An existing network with unexpected settings must be investigated before
starting services. Do not delete networks used by a running deployment.

## 3. Generate local credentials

The following command is for a fresh installation.
It refuses to proceed if any target credential file already exists.

It generates three separate passwords without displaying them.
The values contain no shell or Compose interpolation characters.

```bash
python3 - <<'PY'
import os
import secrets
from pathlib import Path

root = Path("docker")
assert root.is_dir(), "Run from the project root"

targets = [
    root / ".env.soc",
    root / ".env.fluent-bit",
    root / ".env.dashboards",
]
assert not any(p.exists() or p.is_symlink() for p in targets), (
    "Credential files already exist; no files changed"
)

def password():
    return secrets.token_hex(24) + "aA1!"

contents = [
    "OPENSEARCH_INITIAL_ADMIN_PASSWORD=" + password() + "\n",
    "COWRIE_INGEST_USER=twl_ingest\n"
    "COWRIE_INGEST_PASSWORD=" + password() + "\n",
    "OPENSEARCH_USERNAME=kibanaserver\n"
    "OPENSEARCH_PASSWORD=" + password() + "\n",
]

for path, content in zip(targets, contents):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as output:
        output.write(content)
    print(f"Created {path} with mode 0600; password not displayed")
PY
```

These files are excluded from Git. Confirm they are not tracked:

```bash
git ls-files -- \
  docker/.env.soc docker/.env.fluent-bit docker/.env.dashboards
```

The command must return no paths.

Creating these files does not create OpenSearch accounts or change
existing account passwords. Security bootstrap must configure matching
credentials before the collector and Dashboards are started.

`OPENSEARCH_INITIAL_ADMIN_PASSWORD` is an initial-installation input;
editing its value later is not a password rotation procedure.

## 4. Prepare snapshot storage

Prepare ownership of the snapshot directory using a temporary container.
This overrides the image entrypoint and does not start another OpenSearch
instance.

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml \
  run --rm --no-deps --user 0 --entrypoint sh opensearch \
  -c 'chown opensearch:opensearch /mnt/snapshots && chmod 750 /mnt/snapshots'
```

Require a successful exit before continuing.

## 5. Start OpenSearch

Validate the Compose definition without displaying resolved credentials:

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml config --quiet
```

Start only OpenSearch:

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml up -d opensearch
```

Check status and startup logs:

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml ps -a
```

```bash
sudo docker compose --env-file docker/.env.soc \
  -f docker/compose.soc.yaml logs --tail=60 opensearch
```

A running container alone does not establish API readiness.
Do not start the collector or Dashboards yet.

## 6. Verify HTTPS and obtain the deployment CA

Once OpenSearch has finished starting, query its health using the
administrative client certificate inside the container:

```bash
sudo docker exec threatwatch-soc-opensearch-1 \
  curl --silent --show-error --fail-with-body \
  --connect-timeout 10 --max-time 30 \
  --noproxy '*' \
  --cacert /usr/share/opensearch/config/root-ca.pem \
  --cert /usr/share/opensearch/config/kirk.pem \
  --key /usr/share/opensearch/config/kirk-key.pem \
  'https://node-0.example.com:9200/_cluster/health'
```

The request must succeed with certificate and hostname verification.
If startup is still in progress, wait and repeat the query.

Require the intended cluster name `threatwatch-soc`, one data node,
and no unavailable primary shards. Investigate a red cluster before
continuing. A yellow state requires checking which replicas are unassigned.

This request verifies administrative certificate access. Account-password
authentication must be checked separately during security bootstrap.

Copy only the public CA certificate from this deployment for the collector
and Dashboards trust configuration:

```bash
mkdir -p docker/certs

sudo docker exec threatwatch-soc-opensearch-1 \
  cat /usr/share/opensearch/config/root-ca.pem \
  > docker/certs/opensearch-root-ca.pem
```

Check that the copied file is non-empty:

```bash
test -s docker/certs/opensearch-root-ca.pem
```

Use the CA from the new deployment rather than assuming the certificate
present in a repository checkout matches it.

The bundled demo CA and administrative certificate are laboratory
limitations. Do not copy private keys into the repository.

## 7. Configure the Dashboards service password

This step is for a fresh deployment, before creating twl_ingest.
Do not run it against the established laboratory.

The helper reads docker/.env.dashboards, retrieves the current internal
users configuration using the administrative certificate, and preserves
all accounts while changing only the kibanaserver password hash.

It saves a private backup under the ignored docker/security-backups/
directory, checks for intervening account changes, and applies only the
internalusers configuration through securityadmin.sh.

Run from the project root:

```bash
sudo -v
python3 scripts/bootstrap_dashboards_user.py --apply-fresh-install
```

The helper uses the bundled hash tool. The password is not printed, but
is passed as an argument to that tool inside the container; this is not
a guarantee against inspection by a privileged local process.

The backup contains password hashes and must not be committed or shared.
Application is a configuration update, not a validated rollback procedure.

This helper follows the method used successfully in the original lab.
The packaged helper itself has not yet been integration-tested on a
fresh deployment. Account authentication must be validated before
starting Dashboards.

## 8. Configure ingestion access and verify accounts

After the Dashboards service password has been configured, run:

```bash
sudo -v
python3 scripts/bootstrap_ingestion.py --apply-fresh-install
```

The helper:
- Verifies admin and kibanaserver authentication first.
- Before the first PUT, requires the user twl_ingest, role twl_cowrie_ingest
  and its role mapping all to be absent (HTTP 404 for each lookup).
- Refuses existing resources and stops on lookup errors, including transport
  failures and HTTP responses other than 404.
- Applies the versioned role and role mapping.
- Creates twl_ingest using its locally generated password.
- Verifies its expected role and absence of all_access.
- Checks that security role administration is denied with HTTP 403.
- Confirms the default kibanaserver password is rejected.

Role scope is cowrie-*, matching the validated laboratory configuration.

Passwords are supplied to curl through standard input, not its command-line
arguments. HTTPS certificate and hostname verification remain enabled.

Operations are sequential, not transactional. If one fails, investigate
the partially applied state before retrying. No automatic rollback is
provided. Preflight checks are not atomic with the subsequent writes; another
administrator could change resources between a lookup and a PUT. Avoid
concurrent security configuration changes during bootstrap. The fresh-install
path still requires integration validation.

For an already configured deployment, use verification mode only:

```bash
sudo -v
python3 scripts/bootstrap_ingestion.py --check-only
```

Check-only mode sends GET requests and performs authentication checks.
It does not create or update accounts, roles or mappings. Authentication
attempts may be recorded by OpenSearch audit logging.

## 9. Configure indices, retention and snapshots

Install the index template before starting the collector.

Define this shell helper in the installation terminal. It uses verified
HTTPS and the administrative certificate inside the container.
Request bodies are supplied through standard input.

```bash
sudo -v

twl_admin_request() {
  local twl_method="$1"
  local twl_endpoint="$2"
  shift 2

  sudo docker exec -i threatwatch-soc-opensearch-1 \
    curl --silent --show-error --fail-with-body \
    --connect-timeout 10 --max-time 30 \
    --noproxy '*' \
    --cacert /usr/share/opensearch/config/root-ca.pem \
    --cert /usr/share/opensearch/config/kirk.pem \
    --key /usr/share/opensearch/config/kirk-key.pem \
    --request "$twl_method" \
    --header 'Content-Type: application/json' \
    "$@" "https://node-0.example.com:9200${twl_endpoint}"
}
```

Run each request separately and inspect its result. Stop on failure.

Install the versioned index template:

```bash
twl_admin_request PUT /_index_template/twl-cowrie-v1 \
  --data-binary @- < config/opensearch/cowrie-v1-template.json
```

Create the retention policy:

```bash
twl_admin_request PUT /_plugins/_ism/policies/twl-cowrie-retention-30d \
  --data-binary @- < docker/opensearch/policies/cowrie-retention-30d.json
```

On a fresh cluster, the policy's ISM template attaches it to new matching
indices. Existing indices require explicit association. A repeated policy
creation may return a conflict; inspect the existing policy before updating.

Configure future ISM history indices for this single-node lab:

```bash
twl_admin_request PUT /_cluster/settings \
  --data-binary @- < docker/opensearch/settings/single-node-ism-history.json
```

Register snapshot storage:

```bash
twl_admin_request PUT /_snapshot/twl-local-snapshots \
  --data-binary @- <<'JSON'
{
  "type": "fs",
  "settings": {
    "location": "/mnt/snapshots",
    "compress": true
  }
}
JSON
```

Verify access:

```bash
twl_admin_request POST /_snapshot/twl-local-snapshots/_verify
```

The verification must report the OpenSearch node without an error.
Repository registration alone does not create a snapshot.

## 10. Start the remaining services

Start Cowrie first to create its persistent runtime volume:

```bash
sudo docker compose -f docker/compose.yaml config --quiet
sudo docker compose -f docker/compose.yaml up -d cowrie
```

The collector references that volume as an existing external volume.

Validate and start the collector:

```bash
sudo docker compose -f docker/compose.collector.yaml config --quiet
sudo docker compose -f docker/compose.collector.yaml up -d fluent-bit
```

Validate and start Dashboards:

```bash
sudo docker compose -f docker/compose.dashboards.yaml config --quiet
sudo docker compose -f docker/compose.dashboards.yaml up -d dashboards
```

Check all four containers and inspect service logs if any exits:

```bash
sudo docker ps -a --format 'table {{.Names}}\t{{.Status}}'
```

```bash
sudo docker compose -f docker/compose.collector.yaml logs --tail=60 fluent-bit
sudo docker compose -f docker/compose.dashboards.yaml logs --tail=60 dashboards
```

## 11. Open Dashboards and install saved objects

### Browser on the Linux Docker host

Run on the Docker host to obtain the local address:

```bash
sudo docker inspect threatwatch-dashboards-dashboards-1 \
  --format '{{with index .NetworkSettings.Networks "threatwatch-lab_soc_net"}}http://{{.IPAddress}}:5601{{end}}'
```

Open it in a browser on the Linux Docker host. Sign in as admin using
the locally stored admin password and select the Global tenant.

### Browser on the physical host, services in Ubuntu Server VM

The commands below are installation instructions, not evidence of a tested
tunnel. SSH access to `twl-validation` must first be explicitly configured.
Do not assume the VM's previously recorded IP remains current.

In the VM console, identify its current network addresses:

```bash
hostname -I
```

Select the VM address reachable from the physical host. In a terminal in
the VM, obtain the current Dashboards container IP (without a URL prefix):

```bash
sudo docker inspect threatwatch-dashboards-dashboards-1 \
  --format '{{with index .NetworkSettings.Networks "threatwatch-lab_soc_net"}}{{.IPAddress}}{{end}}'
```

On the physical host (`Ubuntu-Latitude-3440`), replace VM_USER, CURRENT_VM_IP
and DASHBOARDS_CONTAINER_IP with the configured SSH username and the values
just obtained. Run and keep this terminal open:

```bash
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:5601:DASHBOARDS_CONTAINER_IP:5601 \
  VM_USER@CURRENT_VM_IP
```

The SSH connection ends at the VM; the VM connects to its own container IP.
The listening port on the physical host is bound only to `127.0.0.1`.
Open `http://127.0.0.1:5601` in the browser **on the physical host**, then
sign in as admin and select the Global tenant. If local port 5601 is occupied,
choose another local port in `-L` and use it in the browser URL. Close the
tunnel with Ctrl+C. Recheck both addresses after VM/container recreation.
Docker services retain their internal networks and no published ports;
this procedure requires no Compose changes.

### Import saved objects and create the monitor

Import dashboards/exports/threatwatch-cowrie-overview.ndjson through
Management > Dashboards Management > Saved objects.

Follow dashboards/README.md. The export contains ten objects.
Empty panels are expected before the first session has been ingested.

In Dev Tools, create the detection monitor by submitting the complete
contents of detections/twl-det-001-monitor.json as the body of:

```http
POST _plugins/_alerting/monitors
```

Record the returned monitor ID. The source definition starts disabled.
Inspect it, then enable it through Alerting > Monitors before the test.

Do not repeat monitor creation to update an existing monitor.

## 12. Generate a controlled validation session

This section is for the new local lab only.

The pinned Cowrie image defaults to UserDB authentication.
Configure an explicit synthetic credential for this walkthrough by
prepending an allow rule to its persistent user database:

```bash
sudo docker exec -i threatwatch-lab-cowrie-1 python3 - <<'PYCODE'
from pathlib import Path

path = Path("/cowrie/cowrie-git/etc/userdb.txt")
rule = "twltest:x:TWL-Synthetic-Only-2026!"
existing = path.read_text() if path.exists() else ""
if rule not in existing.splitlines():
    path.write_text(rule + "\n" + existing)
print("Synthetic Cowrie test rule prepared")
PYCODE
```

This is an intentionally published honeypot credential, not a password
for the host, OpenSearch or another real service. Do not reuse real passwords.

Restart Cowrie to load the configuration:

```bash
sudo docker compose -f docker/compose.yaml restart cowrie
```

Connect from the Docker host:

```bash
TWL_COWRIE_IP=$(sudo docker inspect threatwatch-lab-cowrie-1 \
  --format '{{with index .NetworkSettings.Networks "threatwatch-lab_honeypot_net"}}{{.IPAddress}}{{end}}')

ssh -o PubkeyAuthentication=no \
  -o PreferredAuthentications=password \
  -p 2222 "twltest@${TWL_COWRIE_IP}"
```

Enter TWL-Synthetic-Only-2026! at the password prompt.

Inside the simulated shell, enter each command separately:

```text
echo TWL-INSTALL-CHECK-01
whoami
exit
```

Wait for ingestion, then locate the marker in Dev Tools:

```http
GET cowrie-v1-*/_search
{
  "size": 10,
  "query": {
    "bool": {
      "filter": [
        {"term": {"eventid": "cowrie.command.input"}},
        {"term": {"input.keyword": "echo TWL-INSTALL-CHECK-01"}}
      ]
    }
  }
}
```

Require one marker occurrence for a single test execution.
Record its session ID and inspect all events in that session.

Verify:
- The three command events are present.
- Connection, authentication and session closure events are present.
- Password and message fields are absent from indexed events.
- The current index has the expected field mappings and zero replicas.
- The index has twl-cowrie-retention-30d associated.
- The dashboard shows the new session in a suitable time range.

The original lab's baseline of 45 events does not apply to a fresh install.

Allow approximately one or two minutes for scheduled detection, then query:

```http
GET _plugins/_alerting/monitors/alerts?monitorId=REPLACE_WITH_NEW_MONITOR_ID&alertState=ALL
```

Use the actual ID returned during monitor creation.
Require an ACTIVE alert without errors. After the matching event leaves
the five-minute lookback, allow another scheduled evaluation and verify
COMPLETED without manually executing the monitor.

## 13. Installation acceptance

Before marking a clean installation as validated, record:

- Repository commit and host/tool versions.
- Internal network configuration and absence of published service ports.
- Account verification results from bootstrap_ingestion.py --check-only.
- Successful startup and connectivity of all four services.
- New-session ingestion, mappings, filtering and retention association.
- Dashboard import and session investigation.
- Scheduled alert creation and completion.
- A new snapshot and a restore test using separate target index names.

Use the [reusable snapshot and restore procedure](backup-and-retention.md#reusable-snapshot-and-restore-procedure).
Select existing indices, a new snapshot name and unused restored names;
compare counts from this installation rather than the historical 45-event baseline.
The snapshot created on the original development host is not included
in a repository clone.

Investigate any unassigned replicas. The history setting covers future
ISM history indices; existing internal indices may require separate review.

Do not delete existing data volumes or reuse the running lab as a
substitute for an isolated clean-installation test.

## Known validation limits

- The original deployment's operational tests are documented separately.
- The account verification helper passed against the established lab.
- The packaged fresh-install account mutation paths remain untested.
- The complete installation sequence and synthetic credential setup
  remain pending validation in an isolated fresh environment.
- Demo certificates and local HTTP browser access remain lab limitations.
