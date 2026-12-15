# Three-router configuration with Ansible

Run from the repository root on the Linux or WSL host that runs Docker. The
playbook uses the local Docker CLI and FRR's `vtysh`. It needs Python 3.11+,
Ansible Core 2.16+ and access to that Docker engine. The tested versions
were Python 3.14.4, Ansible Core 2.20.1 and FRRouting 10.7.1.
The older `nca_frr` SSH playbooks still use the separate smoke inventory.

## Reproduce the deployment in isolation

```bash
bash tests/integration/three_node.sh
```

This test needs the local image `quay.io/frrouting/frr:containerlab-10.7.1`.
It starts three disposable FRR containers named `nca-s3-check-R1` through
`nca-s3-check-R3`. It uses `--network none`, dummy interfaces and no host
mounts. The FRR daemons in this image require the Docker capabilities
`NET_ADMIN` and `SYS_ADMIN`. Run the test on a lab host. It removes only the
containers it started, by ID, on exit.

The test projects three changes, applies all three targets and repeats the
play expecting zero changes. It then removes one description on R1 and
sets a conflicting description on R2. The batch must stop before writing
to R1. This tests configuration and read-back. The isolated routers have
no links to each other, so the test cannot measure OSPF convergence or
end-to-end performance.

## Audit an existing Containerlab deployment

Use the topology in [nca-three-node.clab.yml](../topology/three-node/nca-three-node.clab.yml).
The playbook expects all three running routers on the default `clab` network,
the image tag above and the original Containerlab labels. It checks the local
container IDs, hostnames, `zebra`, `ospfd`, target structure and FRR syntax.

```bash
play=(ansible-playbook -i ansible/inventory/three-node.yml ansible/playbooks/configure_three_node.yml)
"${play[@]}" --list-hosts
"${play[@]}"
python3 -m scripts.config_audit.cli history list --reports-root reports/three-node
```

The default audit saves local evidence and returns failure on drift.
It sends no configuration. Add `--check` to skip evidence files as well.

## Preview and apply missing configuration

Review the three version-controlled [targets](../configs/desired/three-node)
and the affected lab before applying. Use the Bash array defined above.

```bash
"${play[@]}" -e nca_mode=apply --check
```

When ready to change the running configuration, run the following command.

```bash
"${play[@]}" -e nca_mode=apply
```

The play requires all three nodes. The preflight permits a merge only when
the running entries form an ordered subset of the desired configuration.
Additional, conflicting or reordered commands stop the batch before writes.
Compliant routers are skipped. On each remaining router, FRR reads the
validated candidate from a temporary file so each daemon can reopen it.
Ansible checks the return code and reads back all three configurations.
A successful command alone cannot establish compliance.

Changes affect runtime only. Containerlab still loads the checked-in files
on deployment. There is no automatic rollback across routers. If a write
fails, inspect the saved evidence and audit again before retrying. Do not
run overlapping deployments or edit the routers during a run.

## Evidence and timings

One UTC run ID covers all three routers. Each device keeps its own history.

| File | Contents |
|---|---|
| `data/raw/three-node/<lab>/<run>/summary.csv` | Before and final scores, write attempts, return codes and elapsed command times |
| `data/raw/three-node/<lab>/<run>/<device>/<phase>/` | FRR version, running configuration and any intermediate or sandbox audit |
| `reports/three-node/<device>/<run>.json` | Final live audit with the raw evidence digest, readable by the history CLI and API |

The raw files and generated reports are ignored by Git. Keep them private.
Sandbox data stays outside dashboard history. A read-only audit uses a
single observation for both score columns. Empty time and return code
fields mean the router was skipped. The `vtysh_elapsed` values include the
Docker command and temporary file handling. Parallel durations cannot be
added to obtain the playbook wall time. The integration script also prints
elapsed wall time for each run. A failed preflight can leave partial
evidence without a summary.

## Back up R1, R2 and R3

Run these Bash commands in a Linux checkout with private storage and POSIX
file permissions. For WSL use its Linux filesystem. Run one workflow at a
time, with no concurrent router changes. The capture reads the existing
`nca-three-node` containers and never writes to them.

```bash
backup=(ansible-playbook -i ansible/inventory/three-node.yml ansible/playbooks/backup_three_node.yml)
"${backup[@]}" --check
"${backup[@]}"
```

The preview discards its temporary copies. The second command retains a
set under `backups/automated/<device>/<backup_id>/`. Each router gets the
same UTC ID. Collection happens independently, so a failed capture can
leave an incomplete set. Use only a set that verifies on all three routers.
Keep the files private. Git ignores this directory. The existing backup API
uses it when the API is running from the same checkout.

Each backup stores the original `daemons`, `frr.conf` and `vtysh.conf` plus
`show version` and `show running-config`. Capture and verification check all
five files against the manifest and SHA-256 checksums. They also restore
the three startup files into a temporary private directory, check their
bytes and permissions and remove those temporary copies. Checksums detect
changes but do not authenticate the source. Use a trusted backup.

To verify an existing set offline, supply the ID printed by the capture.

```bash
read -r -p 'Backup ID > ' id
"${backup[@]}" -e nca_mode=verify -e "nca_backup_id=$id"
```

## Rehearse recovery from the backup

Run the following command from the repository root. The second argument
selects the number of recovery trials. The same Docker image and capabilities
as the isolated deployment test are required. Both tests use the same
container names, so run them separately.

```bash
bash tests/integration/restore_three_node.sh "$id" 5
```

The script starts three disconnected routers, restores the saved running
state and introduces one configuration error per device in each trial.
It compares FRR output directly to the saved runtime after recovery.
The final repeat must have zero changes. It removes only its test
containers on exit. Evidence stays under `data/raw/three-node/sandbox/`.
Each summary records the source backup ID and per-device manifest digest.

The script invokes `configure_three_node.yml` with `nca_mode=restore`,
`nca_lab=sandbox` and an explicit `nca_backup_id`. It validates the saved
runtime against the supported three-node layout before feeding FRR any
commands. The restore uses the saved running configuration even if the
startup files or the current Git targets differ. It can restore missing
commands and correct changed interface descriptions. Conflicting addresses,
additional commands, unsupported layouts or a missing backup stop the
batch before deployment. Use the offline verification command above to
diagnose integrity failures. Recovery never writes startup files into a
router. Direct restore to the live lab is disabled.
