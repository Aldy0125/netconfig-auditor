#!/usr/bin/env bash
# Run from the repository root, using an existing backup of the live lab.
set -euo pipefail
export LC_ALL=C.UTF-8
backup=${1:?Pass the saved UTC backup ID}
trials=${2:-1}
[[ $backup =~ ^[0-9]{8}T[0-9]{12}Z$ && $trials =~ ^[1-9][0-9]?$ ]] || exit 2
play=(ansible-playbook -i ansible/inventory/three-node.yml
      ansible/playbooks/configure_three_node.yml -e nca_lab=sandbox
      -e nca_mode=restore -e "nca_backup_id=$backup")
source tests/integration/frr_sandbox.sh

restore() {
    local step=$1 expected=$2
    shift 2
    echo "=== $step ==="
    TIMEFORMAT="elapsed_seconds %3R"
    time "${play[@]}" "$@" | tee "$log"
    [[ $(grep -Ec "^R[123] +: .*changed=$expected +unreachable=0 +failed=0" "$log") == 3 ]]
}

running() {
    docker exec "$1" vtysh -c 'show running-config'
}

# Prove a clean-start restore without using configs/desired as an input.
restore bootstrap 1
for id in "${ids[@]}"; do
    running "$id" | grep -q 'ip ospf passive'
done

for ((i=1; i<=trials; i++)); do
    docker exec "${ids[0]}" vtysh -c 'configure terminal' -c 'interface eth1' -c 'no description'
    docker exec "${ids[1]}" vtysh -c 'configure terminal' -c 'interface eth1' -c 'description WRONG-LINK'
    docker exec "${ids[2]}" vtysh -c 'configure terminal' -c 'interface eth2' -c 'no ip ospf passive'
    if (( i == 1 )); then
        restore preview 1 --check
    fi
    [[ $(running "${ids[0]}") != *'description H1-LAN'* ]]
    [[ $(running "${ids[1]}") == *'description WRONG-LINK'* ]]
    [[ $(running "${ids[2]}" | grep -c 'ip ospf passive') == 1 ]]
    restore "trial-$i" 1
    # Check actual FRR output independently of the playbook's compliance score.
    for index in 0 1 2; do
        device="R$((index+1))"
        running "${ids[index]}" | cmp -s - "backups/automated/$device/$backup/runtime/running-config.txt"
    done
    echo "PASS: trial-$i matched all three saved runtime files byte for byte."
done
restore repeat 0
echo "PASS: repeated restore made no changes."
