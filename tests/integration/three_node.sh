#!/usr/bin/env bash
# Run from the repository root. Only disposable, unconnected routers are used.
set -euo pipefail
export ANSIBLE_NOCOLOR=1
image=quay.io/frrouting/frr:containerlab-10.7.1
play=(ansible-playbook -i ansible/inventory/three-node.yml
      ansible/playbooks/configure_three_node.yml -e nca_lab=sandbox -e nca_mode=apply)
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

# Projection, real application, then idempotent repeat. Read-back is mandatory.
for step in preview apply repeat; do
    flags=()
    expected=1
    if [[ $step == preview ]]; then flags+=(--check); fi
    if [[ $step == repeat ]]; then expected=0; fi
    echo "=== $step ==="
    time "${play[@]}" "${flags[@]}" | tee "$log"
    [[ $(grep -Ec "^R[123] +: .*changed=$expected +unreachable=0 +failed=0" "$log") == 3 ]]
done

# A missing description on R1 would normally be added. A conflict on R2
# must block that write on R1 before any router is changed by Ansible.
docker exec "${ids[0]}" vtysh -c 'configure terminal' -c 'interface eth1' -c 'no description'
docker exec "${ids[1]}" vtysh -c 'configure terminal' -c 'interface eth1' -c 'description CONFLICT'
if "${play[@]}" >"$log" 2>&1; then
    echo "Expected batch rejection" >&2
    exit 1
fi
grep -q 'Only missing commands can be added' "$log" || { cat "$log"; exit 1; }
running=$(docker exec "${ids[0]}" vtysh -c 'show running-config')
[[ $running == *'interface eth1'* && $running != *'description H1-LAN'* ]]
echo "PASS: conflicting drift blocked the full batch."
