#!/usr/bin/env python3
"""Initial Dashboards password setup for a fresh ThreatWatch deployment."""

import argparse
import base64
import copy
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply-fresh-install", action="store_true")
args = parser.parse_args()
if not args.apply_fresh_install:
    parser.error("Changes require --apply-fresh-install")

ROOT = Path(__file__).resolve().parents[1]
CONTAINER = "threatwatch-soc-opensearch-1"
CONFIG = "/usr/share/opensearch/config"
TOOLS = "/usr/share/opensearch/plugins/opensearch-security/tools"
REMOTE_FILE = "/tmp/twl-bootstrap-internalusers.json"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def run(command, payload=None):
    result = subprocess.run(
        command, input=payload, text=True, capture_output=True
    )
    if result.returncode:
        raise SystemExit(
            "Operation failed; output withheld because it may contain secrets. "
            "Inspect the deployment locally before retrying."
        )
    return result.stdout


def live_users():
    output = run([
        "sudo", "docker", "exec", CONTAINER,
        "curl", "--silent", "--show-error", "--fail",
        "--connect-timeout", "10", "--max-time", "30",
        "--noproxy", "*",
        "--cacert", f"{CONFIG}/root-ca.pem",
        "--cert", f"{CONFIG}/kirk.pem",
        "--key", f"{CONFIG}/kirk-key.pem",
        "https://node-0.example.com:9200/"
        ".opendistro_security/_doc/internalusers",
    ])
    value = json.loads(output)["_source"]["internalusers"]
    for _ in range(4):
        if isinstance(value, dict):
            return value
        if not isinstance(value, str):
            break
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = base64.b64decode(value, validate=True).decode("utf-8")
    if isinstance(value, dict):
        return value
    raise SystemExit("Unsupported internalusers encoding; no changes applied")


def private_json(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as output:
        json.dump(value, output, indent=2)
        output.write("\n")


credentials = {}
for line in (ROOT / "docker/.env.dashboards").read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    key, sep, value = line.partition("=")
    if sep:
        credentials[key] = value

require(credentials.get("OPENSEARCH_USERNAME") == "kibanaserver",
        "Expected Dashboards service user kibanaserver")
password = credentials.get("OPENSEARCH_PASSWORD", "")
require(len(password) >= 20, "Expected a generated service password")
require(password != "kibanaserver", "Default service password refused")

original = live_users()
meta = original.get("_meta", {})
require(isinstance(meta, dict) and meta.get("type") == "internalusers",
        "Unexpected internalusers configuration type; no changes applied")
require(meta.get("config_version") == 2,
        "Unsupported internalusers configuration version; no changes applied")
require("twl_ingest" not in original,
        "Existing ingestion account detected; fresh-install bootstrap refused")
for username in ("admin", "kibanaserver"):
    account = original.get(username)
    require(isinstance(account, dict) and bool(account.get("hash")),
            f"Missing or invalid {username} account; no changes applied")
require(original["kibanaserver"].get("reserved") is True,
        "Expected reserved kibanaserver account; no changes applied")

hash_output = run([
    "sudo", "docker", "exec",
    "-e", "OPENSEARCH_JAVA_HOME=/usr/share/opensearch/jdk",
    CONTAINER, f"{TOOLS}/hash.sh", "-p", password,
])
hashes = re.findall(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}", hash_output)
require(len(hashes) == 1, "Unexpected hash tool output; no changes applied")

updated = copy.deepcopy(original)
updated["kibanaserver"]["hash"] = hashes[0]
check = copy.deepcopy(updated)
check["kibanaserver"]["hash"] = original["kibanaserver"]["hash"]
require(check == original, "Unexpected account changes; no changes applied")

backup_dir = ROOT / "docker/security-backups"
backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
backup = backup_dir / f"internalusers-before-bootstrap-{stamp}.json"
private_json(backup, original)

require(live_users() == original,
        "Live users changed during preparation; no configuration applied")

payload = json.dumps(updated, indent=2) + "\n"
run([
    "sudo", "docker", "exec", "-i", CONTAINER,
    "sh", "-c", f"umask 077; cat > {REMOTE_FILE}",
], payload)

try:
    run([
        "sudo", "docker", "exec",
        "-e", "OPENSEARCH_JAVA_HOME=/usr/share/opensearch/jdk",
        CONTAINER, f"{TOOLS}/securityadmin.sh",
        "-f", REMOTE_FILE, "-t", "internalusers",
        "-h", "node-0.example.com", "-p", "9200",
        "-cn", "threatwatch-soc",
        "-cacert", f"{CONFIG}/root-ca.pem",
        "-cert", f"{CONFIG}/kirk.pem",
        "-key", f"{CONFIG}/kirk-key.pem",
    ])
finally:
    subprocess.run(
        ["sudo", "docker", "exec", CONTAINER, "rm", "-f", REMOTE_FILE],
        capture_output=True,
    )

require(live_users() == updated, "Post-application configuration mismatch")
print("PASS: only the kibanaserver password hash changed")
print(f"Private backup: {backup}")
print("Account-password authentication must still be validated.")
