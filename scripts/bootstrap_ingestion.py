#!/usr/bin/env python3
"""Create ingestion access on a fresh deployment, or verify existing accounts."""

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTAINER = "threatwatch-soc-opensearch-1"
CONFIG = "/usr/share/opensearch/config"
BASE = "https://node-0.example.com:9200"

parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--apply-fresh-install", action="store_true")
mode.add_argument("--check-only", action="store_true")
args = parser.parse_args()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_env(name):
    values = {}
    for line in (ROOT / "docker" / name).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep:
            values[key] = value
    return values


def request(method, path, payload=None, auth=None):
    options = {
        "url": BASE + path,
        "request": method,
        "cacert": f"{CONFIG}/root-ca.pem",
    }
    if auth is None:
        options["cert"] = f"{CONFIG}/kirk.pem"
        options["key"] = f"{CONFIG}/kirk-key.pem"
    else:
        options["user"] = ":".join(auth)
    if payload is not None:
        options["header"] = "Content-Type: application/json"
        options["data"] = json.dumps(payload)

    configuration = "\n".join(
        f"{key} = {json.dumps(value)}" for key, value in options.items()
    ) + "\n"
    result = subprocess.run(
        [
            "sudo", "docker", "exec", "-i", CONTAINER,
            "curl", "--silent", "--show-error",
            "--connect-timeout", "10", "--max-time", "30",
            "--noproxy", "*", "--config", "-",
            "--write-out", "\n%{http_code}",
        ],
        input=configuration, text=True, capture_output=True,
    )
    require(result.returncode == 0, "HTTPS request failed; details withheld")
    body, status = result.stdout.rsplit("\n", 1)
    return int(status), body


def verify_account(username, password, expected_role):
    require(bool(password), f"Missing local password for {username}")
    status, body = request(
        "GET", "/_plugins/_security/authinfo", auth=(username, password)
    )
    require(status == 200, f"{username}: authentication returned HTTP {status}")
    roles = json.loads(body).get("roles", [])
    require(expected_role in roles, f"{username}: expected role missing")
    print(f"PASS: {username} authenticates with expected role over verified HTTPS")
    return roles


admin = read_env(".env.soc")
ingest = read_env(".env.fluent-bit")
dashboards = read_env(".env.dashboards")

require(ingest.get("COWRIE_INGEST_USER") == "twl_ingest",
        "Expected ingestion user twl_ingest")
require(dashboards.get("OPENSEARCH_USERNAME") == "kibanaserver",
        "Expected Dashboards service user kibanaserver")
require(bool(ingest.get("COWRIE_INGEST_PASSWORD")),
        "Missing ingestion password")

verify_account(
    "admin", admin.get("OPENSEARCH_INITIAL_ADMIN_PASSWORD", ""), "all_access"
)
verify_account(
    "kibanaserver", dashboards.get("OPENSEARCH_PASSWORD", ""), "kibana_server"
)

if args.apply_fresh_install:
    for endpoint in (
        "/_plugins/_security/api/internalusers/twl_ingest",
        "/_plugins/_security/api/roles/twl_cowrie_ingest",
        "/_plugins/_security/api/rolesmapping/twl_cowrie_ingest",
    ):
        status, _ = request("GET", endpoint)
        require(status != 200,
                f"Fresh-install creation refused: resource exists at {endpoint}")
        require(status == 404,
                f"Fresh-install lookup failed: HTTP {status} at {endpoint}")

    security = ROOT / "config/opensearch/security"
    operations = [
        (
            "/_plugins/_security/api/roles/twl_cowrie_ingest",
            json.loads((security / "twl-cowrie-ingest-role.json").read_text()),
        ),
        (
            "/_plugins/_security/api/rolesmapping/twl_cowrie_ingest",
            json.loads((security / "twl-cowrie-ingest-mapping.json").read_text()),
        ),
        (
            "/_plugins/_security/api/internalusers/twl_ingest",
            {
                "password": ingest["COWRIE_INGEST_PASSWORD"],
                "backend_roles": [],
                "attributes": {},
                "description": "ThreatWatch Cowrie ingestion service",
            },
        ),
    ]
    for endpoint, payload in operations:
        status, _ = request("PUT", endpoint, payload)
        require(200 <= status < 300,
                f"Configuration failed: HTTP {status} at {endpoint}")
    print("PASS: ingestion role, mapping and account configured")

roles = verify_account(
    "twl_ingest", ingest["COWRIE_INGEST_PASSWORD"], "twl_cowrie_ingest"
)
require("all_access" not in roles, "Unexpected all_access role on ingestion user")

status, _ = request(
    "GET", "/_plugins/_security/api/roles",
    auth=("twl_ingest", ingest["COWRIE_INGEST_PASSWORD"]),
)
require(status == 403,
        f"Expected ingestion security API denial; received HTTP {status}")
print("PASS: ingestion account denied access to security role administration")

status, _ = request(
    "GET", "/_plugins/_security/authinfo",
    auth=("kibanaserver", "kibanaserver"),
)
require(status == 401,
        f"Expected default service password rejection; received HTTP {status}")
print("PASS: default kibanaserver password rejected")

if args.check_only:
    print("Check-only mode: no configuration changes requested.")
