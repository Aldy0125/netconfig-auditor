#!/usr/bin/env bash
# Run from the repository root. Only disposable, unconnected routers are used.
set -euo pipefail
export ANSIBLE_NOCOLOR=1
play=(ansible-playbook -i ansible/inventory/three-node.yml
      ansible/playbooks/configure_three_node.yml -e nca_lab=sandbox -e nca_mode=apply)
source tests/integration/frr_sandbox.sh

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
