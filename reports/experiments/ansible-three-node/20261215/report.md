# Ansible three-router verification, 15 December 2026

Code under test was `eb040ff`. Follow the [Ansible guide](../../../../ansible/README.md)
to reproduce the isolated test and the live read-only audit. The
[per-router CSV](summary.csv) contains observed results. Timestamps are in UTC.

| Run | Scope | Matched per router | Routers written | Elapsed |
|---|---|---|---:|---:|
| `20261215T143122112497Z` | Isolated deployment | 4/21 to 21/21 | 3 | 4.922 s |
| `20261215T143127031998Z` | Isolated repeat | 21/21 to 21/21 | 0 | 3.665 s |
| `20261215T143133468799Z` | Active lab audit | 21/21 | 0 | 2.386 s |

Each elapsed time covers one complete Ansible invocation, including checks,
evidence capture and reporting. Container creation and teardown are excluded.
The CSV records separate command durations on each router. The three
routers ran in parallel. These are single observations from a functional
test. They do not establish an average deployment time or speedup over
manual configuration.

During development, passing the candidate via `/dev/stdin` to the applying
FRR processes returned success with only 13/21 entries present. Read-back
caught the missing OSPF entries. The measured version uses a temporary file
that each daemon can reopen. A separate negative test confirmed that
conflicting drift on R2 blocked an otherwise eligible change on R1.

The three isolated routers used dummy interfaces. The live lab retained
one FULL OSPF neighbor on R1, two on R2 and one on R3. Only the live audit
was included in the local API test. It added three distinct device records
with one common run ID. With the existing history, the test instance
returned 11 audits across three devices. No production records were updated.
