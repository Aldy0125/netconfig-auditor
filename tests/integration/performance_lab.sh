#!/usr/bin/env bash
# Invoked as root solely to build veth pairs. Run measurements as the operator.
set -euo pipefail
operator=${SUDO_USER:-${1:-}}
[[ $EUID == 0 && -n $operator && $(id -u "$operator") != 0 ]] || {
    echo "Run with sudo from the repository root" >&2; exit 2;
}
declare -A ids
cleanup() {
    for id in "${ids[@]}"; do docker rm -f "$id" >/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 130' INT TERM
for node in H1 H2 R1 R2 R3; do
    flags=(--pull never --network none --hostname "$node" --cap-add NET_ADMIN
           --name "nca-s3-check-$node" --label nca.sandbox=stage3 --label "clab-node-name=$node")
    if [[ $node == R* ]]; then
        id=$(docker run -d "${flags[@]}" --cap-add SYS_ADMIN --sysctl net.ipv4.ip_forward=1 \
            quay.io/frrouting/frr:containerlab-10.7.1 sh -ec '
              sed -i "s/^ospfd=no/ospfd=yes/" /etc/frr/daemons
              touch /etc/frr/frr.conf
              echo "service integrated-vtysh-config" >/etc/frr/vtysh.conf
              exec /usr/lib/frr/docker-start')
    else
        id=$(docker run -d "${flags[@]}" nca-network-host:1.0 sleep 3600)
    fi
    ids[$node]=$id
done
link() {
    local left right
    left=$(docker inspect -f '{{.State.Pid}}' "${ids[$1]}")
    right=$(docker inspect -f '{{.State.Pid}}' "${ids[$3]}")
    ((left > 1 && right > 1))
    ip link add name "$2" netns "$left" type veth peer name "$4" netns "$right"
    docker exec "${ids[$1]}" ip link set "$2" up
    docker exec "${ids[$3]}" ip link set "$4" up
}
link H1 eth1 R1 eth1
link R1 eth2 R2 eth1
link R2 eth2 R3 eth1
link R3 eth2 H2 eth1
for host in H1 H2; do
    if [[ $host == H1 ]]; then lan=1; remote=3; else lan=3; remote=1; fi
    docker exec "${ids[$host]}" ip addr add "10.10.$lan.2/24" dev eth1
    docker exec "${ids[$host]}" ip route add "10.10.$remote.0/24" via "10.10.$lan.1"
    for port in 5201 5202; do docker exec -d "${ids[$host]}" iperf3 -s -p "$port"; done
done
for dev in eth1 eth2; do
    docker exec "${ids[R2]}" tc qdisc add dev "$dev" root tbf rate 25mbit burst 32kb latency 20ms
    docker exec "${ids[R2]}" tc qdisc show dev "$dev"
done
runuser -u "$operator" -- env PYTHONDONTWRITEBYTECODE=1 ANSIBLE_NOCOLOR=1 \
    python3 -u -m scripts.network.experiment "${ids[H1]}" "${ids[H2]}" "${ids[R2]}"
