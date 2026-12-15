#!/usr/bin/env bash
# Run from the repository root. Only disposable, unconnected routers are used.
set -euo pipefail
export ANSIBLE_NOCOLOR=1
image=quay.io/frrouting/frr:containerlab-10.7.1
ids=()
log=$(mktemp)
cleanup() {
    rm -f "$log"
    for id in "${ids[@]}"; do docker rm -f "$id" >/dev/null; done
}
trap cleanup EXIT
trap 'exit 130' INT TERM

for node in R1 R2 R3; do
    id=$(docker run --pull never -d --network none --cap-add NET_ADMIN --cap-add SYS_ADMIN \
        --hostname "$node" --name "nca-s3-check-$node" --label nca.sandbox=stage3 \
        --label "clab-node-name=$node" "$image" sh -ec '
            sed -i "s/^ospfd=no/ospfd=yes/" /etc/frr/daemons
            touch /etc/frr/frr.conf
            echo "service integrated-vtysh-config" > /etc/frr/vtysh.conf
            for dev in eth1 eth2; do
                ip link add name "$dev" type dummy
                ip link set "$dev" up
            done
            exec /usr/lib/frr/docker-start')
    ids+=("$id")
done

for id in "${ids[@]}"; do
    for attempt in {1..30}; do
        daemons=$(docker exec "$id" vtysh -c 'show daemons' 2>/dev/null || true)
        if [[ $daemons == *ospfd* && $daemons == *zebra* ]]; then break; fi
        sleep 1
    done
    [[ $daemons == *ospfd* && $daemons == *zebra* ]] || exit 1
done
