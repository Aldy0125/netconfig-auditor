# Manual versus automated configuration timing

Status: procedure prepared on 17 December 2026; no measurements collected. The operator explicitly deferred the manual session. This document contains no experimental result.

## Question and scope

Measure how long one human operator and the existing Ansible workflow take to configure the same three FRR routers from the same baseline, and whether both reach the same desired state. Use a disposable isolated lab. Never use the active `clab-nca-three-node-*` routers for this experiment.

Use `configs/desired/three-node/` as the target. Review `ansible/README.md`, `ansible/playbooks/configure_three_node.yml` and the existing isolated integration launcher before adapting a timing harness. Do not run the active inventory's default apply command against the experimental targets.

## Preflight before any configuration

1. Obtain permission for the isolated lab session. Inspect WSL startup recovery services before starting the distro; they may recover the active lab automatically.
2. Record the checkout SHA, clean/dirty state, Python/Ansible/FRR/Docker versions, host CPU/RAM and concurrent workload. Keep credentials out of the record.
3. Give experimental containers unique names and a run label. Record their IDs and confirm they differ from every active lab ID. Use no host port exposure or mounts containing real backups. Cleanup may remove only IDs created for this experiment.
4. Confirm inventory resolves to exactly the three experimental IDs with `--list-hosts`. Independently inspect the resolved target mapping before allowing any apply.
5. Prepare identical baseline configurations and interfaces for both methods. Verify baseline hashes and mismatch counts on all three routers before every trial. Do not reset an active router.
6. Give the human the same desired-state specification and written instructions used by automation. Record familiarity and one excluded practice trial for each method. Agree whether pasting individual CLI command blocks is allowed; keep that rule constant. No scripts, loops, Ansible or agent-operated commands in the human arm.

## Trials and clock definitions

Run five paired rounds (ten measured trials). Alternate order: manual then automated in rounds 1, 3 and 5; automated then manual in rounds 2 and 4. Reset and verify the isolated baseline between each trial, outside its timed interval. Keep target size, image versions, CPU limits and network setup constant. Do not run other experiments concurrently.

Use one monotonic clock on the lab host for timing and UTC timestamps for correlation. Preflight, container creation and baseline reset are excluded. Record separately:

- Configuration interval: start immediately before the operator's first configuration action or dispatch of the Ansible command; end when the last manual configuration command completes or the Ansible process exits. Manual typing and correction time remain included. The Ansible process includes its own preflight and read-back; disclose this difference.
- Verified completion interval (primary comparison): same start; end when the same independent validator confirms all three routers match the desired state. Include corrective attempts and validation in both arms.
- If connected hosts are included, record OSPF convergence and bidirectional reachability separately. Do not label configuration completion as service recovery.

Set a trial limit before collection, for example 15 minutes, and retain timed-out/failed trials. A failure has no successful completion time; do not encode it as zero or remove it from the success-rate denominator. Preserve error/retry counts and the reason for any excluded trial. A repeat receives a new trial ID.

The human operator must perform the manual arm. An AI agent typing commands is not a measurement of human configuration time.

## Validation and evidence

Success requires all three routers to pass the same normalized desired-state checks, with no unapproved added or conflicting commands. Where applicable, record the actual match denominator rather than assuming 21 entries forever. Store raw transcripts, configuration captures, timestamps and validator output privately under `data/raw/`; publish only reviewed aggregates and non-sensitive metadata.

Use these CSV columns when real observations exist (no placeholder rows):

```text
trial_id,round,method,order,operator_id,checkout_sha,started_at_utc,configuration_seconds,verified_completion_seconds,success,routers_verified,routers_expected,error_count,retry_count,baseline_digest,evidence_digest,notes
```

Calculate configuration success rate as `100 * successful_trials / attempted_trials` separately for each method. For successful durations report n, mean, sample standard deviation, minimum and maximum. Also report all attempts and failures. State the number of complete successful pairs before calculating paired time differences. A ratio of mean manual to mean automated time is descriptive for this operator and lab only; do not generalize it to all engineers.

No speedup, manual success rate or comparison chart may be added until the actual data and evidence pass review.
