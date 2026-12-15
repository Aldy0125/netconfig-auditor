# Three-router backup and recovery, 15 December 2026

Code under test was `1b28fec`. See the [reproduction steps](../../../../ansible/README.md#back-up-r1-r2-and-r3)
and the [per-router measurements](recovery.csv). All IDs use UTC.

## Backup verification

Ansible read three FRR 10.7.1 routers in the active Containerlab topology
under one set ID, `20261215T143753059079Z`. Collection took 2.102 seconds,
including verification. A separate offline verification took 0.781 seconds.

| Check | Result |
|---|---:|
| Configuration files and runtime evidence verified by SHA-256 | 15/15 |
| Startup files restored to temporary directories with matching bytes and modes | 9/9 |
| Backup sets recognized by the local backend inventory, one per device | 3/3 |
| Archived files reverified after extracting the private archive | 15/15 |

The startup files and runtime captures are independent. The private archive
was kept outside Git. Only the measurements are published.

## Controlled recovery

Three disposable, disconnected FRR containers first loaded the saved running
configuration from a clean start in 5.609 seconds. In each subsequent trial,
R1 lost its eth1 description, R2 received an incorrect eth1 description and
R3 lost the passive OSPF setting on eth2. Ansible detected 20 of 21 matching
entries on each router and restored all 21. After each trial, a separate
byte comparison checked the complete FRR running configuration against the
original capture for each device.

| Trial | Three-router time in seconds | Exact runtime matches |
|---:|---:|---:|
| 1 | 7.014 | 3/3 |
| 2 | 5.791 | 3/3 |
| 3 | 5.811 | 3/3 |
| 4 | 6.521 | 3/3 |
| 5 | 5.889 | 3/3 |

Mean recovery time was **6.205 seconds**, median 5.889 seconds and sample
standard deviation 0.543 seconds. All 15 device recoveries passed. The
final repeat skipped all three writes.

Each observation covers one full Ansible invocation including backup
verification, deployment, FRR read-back and reporting. It excludes the
deliberate changes and independent byte comparisons. For statistics, use
only `trial-1` through `trial-5` and count `batch_seconds` once per run ID.
The three device rows describe parallel work. The bootstrap, preview and
final repeat are separate checks. The routers shared no network links.
The times do not measure OSPF convergence, traffic interruption or a live
network outage.

## Failure checks

A modified copy of R2's runtime evidence failed the file size check.
The batch stopped with all three isolated routers still unconfigured.
The original backup remained intact. A request to restore to the live lab
in check mode also failed at the initial target guard. The active routers
were read only throughout the experiment.
