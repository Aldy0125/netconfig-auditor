# Project 4 academic readiness

Reviewed against the user's eight-page `Panduan_Final_Project_Antar_Jaringan_Revisi_261124_113930 _1_.pdf` on 17 December 2026. The module is a requirements source, not authorization to alter live routers. Project 4, Group 4, Electrical Engineering, Institut Teknologi Del.

| Requirement | Evidence and status |
|---|---|
| Automate at least three nodes (p. 3) | R1/R2/R3 isolated application, read-back, idempotence and rejected conflicts: [Ansible report](../reports/experiments/ansible-three-node/20261215/report.md). Historical verification, not a current runtime claim. |
| Manual versus automatic configuration time (p. 3) | Outstanding. [Procedure](manual-configuration-timing.md) prepared; human session deferred by user. |
| Configuration consistency (p. 3) | Recorded 21/21 desired entries per router and no writes on repeat in the Ansible report. |
| Detect and recover configuration errors (p. 3) | [Five recovery trials](../reports/experiments/three-scenarios/20261215/report.md) and [backup rehearsal](../reports/experiments/three-node-restore/20261215/report.md). Distinguish runtime replay from service recovery. |
| Evaluate network after configuration (p. 3) | Normal, load and post-recovery data, five trials each, both directions, in [scenario report](../reports/experiments/three-scenarios/20261215/report.md). |
| Real network and traffic (p. 4) | FRR processes and actual iPerf3/ICMP traffic over virtual interfaces; containers are explicitly allowed. Current WSL runtime remains unverified while stopped. |
| Latency, jitter, throughput, loss, recovery (p. 5) | Published CSVs and methodology distinguish RTT from one-way delay, receiver goodput, mean UDP loss from pooled packet loss, and service recovery from configuration replay. |
| Configuration time and success rate (p. 5) | Historical automated timings exist. Repeated comparable manual/automatic durations and success rates are incomplete. Do not count software unit tests as network configuration success. |
| Five repeats, controls, raw data, failed trials, statistics (p. 5) | Scenario report, summary/traffic/recovery CSVs and [reproduction guide](../tests/integration/PERFORMANCE.md). Preserve private original evidence and failed pilot records. |
| Interpret mechanisms (p. 5) | Discuss shaped link capacity, competing UDP traffic, queueing, OSPF convergence and read-back. Do not compare unshaped 9 December results directly with the shaped 15 December lab. |
| Mini research paper (p. 6) | Final integrated PDF not verified in this checkout. Required: authors/NIM, abstract, introduction, theory, design, implementation, methodology, results/discussion, conclusion, IEEE references and appendix. |
| Final deliverables (p. 7) | Source, topology, README and published experiment CSVs exist. Final PDF, slides, demonstration video and contribution records still require completion/verification. Raw private configs and secrets must not be submitted publicly. |
| Live demonstration and individual assessment (pp. 7-8) | Required 10-minute presentation, 10-minute live demo, 20-minute Q&A. Video does not replace the demo. All listed members must explain their actual contribution. |
| Academic integrity (p. 8) | AI assistance allowed; students must understand and take responsibility for code/results. Never fabricate observations, participation or authorship. |

## Demo sequence

Use the checked checkout and local private workspace. Before the session, verify current API health, the historical dataset source, expected inventory and the lab's actual OSPF state. API data can be historical even when the service is healthy.

1. Explain topology, desired-state files and the public/private boundary.
2. Show public recorded measurements and their units, repetitions and limits.
3. Authenticate privately to inventory, audit history/diff and backup metadata. Hide the token and private configuration evidence from public recordings.
4. Download the Ansible command plan and explain that this does not execute it.
5. Show the experiment report index and checkout SHA.
6. Demonstrate live automation only after target inspection and permission, using the isolated lab. Keep historical evidence available as a fallback, explicitly labeled; it does not replace the required working demo.

WSL must be running for the Linux network lab. A Windows-only API/UI review verifies application behavior but does not verify FRR or OSPF. Hosting migration and DNS changes remain deferred.
