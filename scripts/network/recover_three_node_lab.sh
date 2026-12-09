#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="/home/aldy_putra_manurung/netconfig-auditor"
TOPOLOGY="$PROJECT_DIR/topology/three-node/nca-three-node.clab.yml"
LOCK_FILE="/run/lock/nca-recovery.lock"

DOCKER_WAIT=60
NODE_WAIT=60
OSPF_WAIT=90
ROUTE_WAIT=90
PING_ATTEMPTS=5
PING_RETRY_DELAY=2

export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

log() {
    printf '[%s] %s\n' "$(date --iso-8601=seconds)" "$*"
}

fail() {
    log "ERROR: $*"
    exit 1
}

log "===== NETCONFIG AUDITOR AUTOMATIC RECOVERY ====="

for cmd in docker containerlab timeout flock awk grep ping; do
    command -v "$cmd" >/dev/null 2>&1 ||
        fail "Required command unavailable: $cmd"
done

[[ -r "$TOPOLOGY" ]] ||
    fail "Topology file unavailable: $TOPOLOGY"

cd "$PROJECT_DIR"

exec 9>"$LOCK_FILE"

flock -w 60 9 ||
    fail "Could not acquire recovery lock"

log "Checking Docker availability"

docker_ready=false

for ((i=1; i<=DOCKER_WAIT; i++)); do
    if docker info >/dev/null 2>&1; then
        docker_ready=true
        break
    fi
    sleep 1
done

[[ "$docker_ready" == true ]] ||
    fail "Docker did not become ready"

log "Docker is ready"

log "Validating topology"

timeout 30s containerlab validate -t "$TOPOLOGY" ||
    fail "Topology validation failed"

log "Reconciling Containerlab topology"

timeout 180s containerlab deploy -t "$TOPOLOGY" ||
    fail "Containerlab reconciliation failed"

log "Waiting for all nodes"

for node in H1 R1 R2 R3 H2; do
    container="clab-nca-three-node-$node"
    ready=false

    for ((i=1; i<=NODE_WAIT; i++)); do
        status="$(
            docker inspect \
                --format '{{.State.Status}}' \
                "$container" 2>/dev/null || true
        )"

        if [[ "$status" == "running" ]]; then
            ready=true
            break
        fi

        sleep 1
    done

    [[ "$ready" == true ]] ||
        fail "$node did not become running"

    log "$node is running"
done

log "Waiting for data-plane interfaces"

declare -A interfaces=(
    [H1]="eth1"
    [R1]="eth1 eth2"
    [R2]="eth1 eth2"
    [R3]="eth1 eth2"
    [H2]="eth1"
)

for node in H1 R1 R2 R3 H2; do
    container="clab-nca-three-node-$node"

    for iface in ${interfaces[$node]}; do
        ready=false

        for ((i=1; i<=30; i++)); do
            if docker exec "$container" \
                ip link show dev "$iface" >/dev/null 2>&1; then
                ready=true
                break
            fi
            sleep 1
        done

        [[ "$ready" == true ]] ||
            fail "$node interface $iface unavailable"
    done

    log "$node data-plane interfaces available"
done

log "Restoring H1 configuration"

docker exec clab-nca-three-node-H1 \
    ip link set dev eth1 up

docker exec clab-nca-three-node-H1 \
    ip address replace 10.10.1.2/24 dev eth1

docker exec clab-nca-three-node-H1 \
    ip route replace 10.10.3.0/24 \
    via 10.10.1.1 dev eth1

log "Restoring H2 configuration"

docker exec clab-nca-three-node-H2 \
    ip link set dev eth1 up

docker exec clab-nca-three-node-H2 \
    ip address replace 10.10.3.2/24 dev eth1

docker exec clab-nca-three-node-H2 \
    ip route replace 10.10.1.0/24 \
    via 10.10.3.1 dev eth1

log "Verifying IPv4 configuration"

assert_ip() {
    local container="$1"
    local iface="$2"
    local expected="$3"
    local output

    output="$(
        docker exec "$container" \
            ip -o -4 addr show dev "$iface"
    )" || return 1

    [[ "$output" == *"$expected"* ]]
}

assert_ip clab-nca-three-node-H1 eth1 10.10.1.2/24 ||
    fail "H1 IPv4 verification failed"

assert_ip clab-nca-three-node-R1 eth1 10.10.1.1/24 ||
    fail "R1 eth1 IPv4 verification failed"

assert_ip clab-nca-three-node-R1 eth2 10.10.12.1/30 ||
    fail "R1 eth2 IPv4 verification failed"

assert_ip clab-nca-three-node-R2 eth1 10.10.12.2/30 ||
    fail "R2 eth1 IPv4 verification failed"

assert_ip clab-nca-three-node-R2 eth2 10.10.23.1/30 ||
    fail "R2 eth2 IPv4 verification failed"

assert_ip clab-nca-three-node-R3 eth1 10.10.23.2/30 ||
    fail "R3 eth1 IPv4 verification failed"

assert_ip clab-nca-three-node-R3 eth2 10.10.3.1/24 ||
    fail "R3 eth2 IPv4 verification failed"

assert_ip clab-nca-three-node-H2 eth1 10.10.3.2/24 ||
    fail "H2 IPv4 verification failed"

log "All eight data-plane IPv4 assignments verified"

log "Waiting for OSPF convergence"

neighbor_count() {
    local container="$1"
    local output

    output="$(
        docker exec "$container" \
            vtysh -c "show ip ospf neighbor" 2>/dev/null
    )" || return 1

    printf '%s\n' "$output" |
        awk '/Full\// {count++} END {print count+0}'
}

ospf_ready=false

for ((i=1; i<=OSPF_WAIT; i++)); do
    r1="$(neighbor_count clab-nca-three-node-R1 || echo 0)"
    r2="$(neighbor_count clab-nca-three-node-R2 || echo 0)"
    r3="$(neighbor_count clab-nca-three-node-R3 || echo 0)"

    if [[ "$r1" == 1 && "$r2" == 2 && "$r3" == 1 ]]; then
        ospf_ready=true
        break
    fi

    sleep 1
done

[[ "$ospf_ready" == true ]] ||
    fail "OSPF adjacency did not reach expected FULL state"

log "OSPF adjacency verified: R1=1 R2=2 R3=1"

log "Waiting for OSPF routes to enter Linux routing tables"

route_installed() {
    local container="$1"
    local prefix="$2"
    local output

    output="$(
        docker exec "$container" \
            ip -4 route show exact "$prefix" 2>/dev/null
    )" || return 1

    [[ -n "$output" && "$output" == *"proto ospf"* ]]
}

route_ready=false

for ((i=1; i<=ROUTE_WAIT; i++)); do
    if route_installed clab-nca-three-node-R1 10.10.3.0/24 &&
       route_installed clab-nca-three-node-R3 10.10.1.0/24; then
        route_ready=true
        break
    fi

    sleep 1
done

[[ "$route_ready" == true ]] ||
    fail "Remote OSPF routes were not installed"

log "R1 remote OSPF route verified"
log "R3 remote OSPF route verified"

wait_for_ping() {
    local container="$1"
    local destination="$2"
    local label="$3"
    local attempt

    for ((attempt=1; attempt<=PING_ATTEMPTS; attempt++)); do
        log "Testing $label connectivity: attempt $attempt/$PING_ATTEMPTS"

        if timeout 15s docker exec "$container" \
            ping -c 3 -W 2 "$destination"; then
            return 0
        fi

        if (( attempt < PING_ATTEMPTS )); then
            log "Connectivity not ready; retrying in ${PING_RETRY_DELAY}s"
            sleep "$PING_RETRY_DELAY"
        fi
    done

    return 1
}

log "Testing H1 to H2 connectivity"

wait_for_ping clab-nca-three-node-H1 10.10.3.2 "H1 to H2" ||
    fail "H1 to H2 connectivity failed after retries"

log "Testing H2 to H1 connectivity"

wait_for_ping clab-nca-three-node-H2 10.10.1.2 "H2 to H1" ||
    fail "H2 to H1 connectivity failed after retries"


log "===== NETWORK RECOVERY SUCCESS ====="

exit 0
