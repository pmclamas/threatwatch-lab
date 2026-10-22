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
