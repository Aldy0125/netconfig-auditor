# Traffic and fault recovery on 15 December 2026

Run `20261215T151318261638Z` used the controller in `f986863` on WSL2
with FRR 10.7.1, Ansible Core 2.20.1 and iPerf3 3.17.1. Five rounds
produced 15 scenario runs, 30 directional observations and five recovery
traces. The [reproduction guide](../../../../tests/integration/PERFORMANCE.md)
defines the isolated topology, schedule, probe windows and timing rules.

## Traffic results

Each row averages five trials in one direction. The fault rows describe
traffic **after** bidirectional service returned.

| Scenario | Direction | TCP Mbps | UDP Mbps | RTT ms | UDP jitter ms | UDP loss % |
|---|---|---:|---:|---:|---:|---:|
| Normal | H1 to H2 | 23.054 | 4.999 | 0.023 | 0.131 | 0.000 |
| Normal | H2 to H1 | 22.883 | 4.999 | 0.027 | 0.141 | 0.000 |
| High load | H1 to H2 | 4.482 | 4.889 | 54.371 | 0.113 | 1.644 |
| High load | H2 to H1 | 4.421 | 4.822 | 54.378 | 0.116 | 2.980 |
| After recovery | H1 to H2 | 22.966 | 4.999 | 0.022 | 0.072 | 0.000 |
| After recovery | H2 to H1 | 23.124 | 4.999 | 0.023 | 0.072 | 0.000 |

Both R2 egress links were shaped to 25 Mbps. The background UDP sender
averaged about 20 Mbps per direction. With that traffic running, mean TCP
receiver throughput across both directions fell from 22.968 to 4.452 Mbps
per direction, a drop of 80.6%. Mean RTT during UDP testing rose from
0.025 to 54.375 ms. All 420 high-load ICMP probes returned, yet the
foreground UDP receivers lost 602 of 26,040 datagrams. The reverse loss
rate reached 9.14% in round five. The average conceals that variation.
These measurements cannot be compared directly to the unshaped
9 December baseline.

## Recovering the missing R2 address

| Round | Detection s | Ansible s | Two-way recovery s |
|---:|---:|---:|---:|
| 1 | 0.709 | 5.379 | 15.249 |
| 2 | 0.201 | 4.129 | 8.809 |
| 3 | 0.518 | 4.226 | 9.958 |
| 4 | 0.279 | 5.429 | 16.867 |
| 5 | 0.225 | 3.876 | 11.073 |
| Mean | 0.386 | 4.608 | 12.391 |
| Sample standard deviation | 0.220 | 0.738 | 3.489 |

Ansible detected one missing entry on R2, restored its eth2 address and
verified 21/21 entries on all three routers in all five trials. R1 and R3
required no writes. Detection and recovery are measured from the same
fault command dispatch. Ansible timing covers a different, overlapping
interval. Recovery requires three consecutive ping replies per direction.
The mean includes command latency, one second of deliberate delay before
starting Ansible, routing convergence and the probe sampling interval.
The experiment does not isolate any one of these contributions.

## Evidence and limits

- [Traffic per trial](traffic.csv) includes receiver counts, background rates
  and CPU busy percentage for the Linux host.
- [Recovery observations](recovery.csv) link the configuration audits to
  separate forward and reverse recovery times.
- [Statistics](summary.csv) include sample size, mean, sample standard
  deviation, minimum and maximum.

A preliminary connectivity test ran before routing stabilized. An earlier
fault pilot also stopped recording on an ICMP unreachable response.
Neither is part of this run. The measured controller waits for actual
two-way replies before testing and keeps probes running through outages.
The private evidence ZIP retains the interrupted pilot separately. Its
SHA-256 digest is
`7ec7bb169821a1bc68fbf835604ba402a82907a7bdebe2dc2a92bc2d56773906`.

Only the isolated copy experienced the fault. These data do not estimate
internet capacity, production outage durations or human configuration time.
The existing public dashboard continues to display its original baseline.
