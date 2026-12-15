# Reproduce the five-node experiment

Use a dedicated Linux or WSL2 Docker host. This test uses a copy of the
three-node topology with no external network, host ports or host mounts.
The active Containerlab deployment can remain running. Do not run the
other FRR sandbox tests at the same time. They share container names.

You need Python 3.11+, Ansible Core 2.16+, Bash, iproute2, Docker Engine,
a Linux kernel with veth and TBF support and the standard Linux utilities
including runuser. The host user must be able to run Docker and Ansible.
The launcher needs root for the veth pairs. FRR uses NET_ADMIN and SYS_ADMIN
inside the disposable routers. Run from the repository root on a Linux
filesystem. Use a local Docker engine with the same PID namespace as the
launcher.

```bash
docker build -t nca-network-host:1.0 topology/three-node/host
docker pull quay.io/frrouting/frr:containerlab-10.7.1
sudo bash tests/integration/performance_lab.sh
```

The launcher starts five containers with Docker networking disabled,
wires only those containers, then runs the controller as the invoking
non-root user. Cleanup removes only the container IDs created by this
run. The test uses IP numbering and Ansible targets from
`configs/desired/three-node`. H1 and H2 have only a route to the opposite
LAN. Router R2 shapes both egress interfaces to 25 Mbps, with a 32 KB
burst and a 20 ms TBF latency parameter. That parameter does not specify
a fixed RTT. OSPF must reach two FULL neighbors on R2 and both hosts must
receive three ping replies before measurements start.

## Schedule

One run contains five rounds. Each round rotates the order of fault,
normal and high-load measurements by one position. Traffic is simultaneous
in both directions. Each direction uses an independent iPerf3 client and
server. Each traffic measurement has two phases.

1. Send UDP at 5 Mbps with 1,200-byte datagrams for five seconds. Run 42
   ICMP probes about 100 ms apart alongside UDP. Report delivered RTT,
   ICMP loss, UDP goodput, receiver jitter and UDP loss separately.
2. Measure TCP receiver goodput for four seconds after the UDP probe.

Normal operation has no background traffic. Under high load each host
also sends 20 Mbps of UDP in the opposite direction for 16 seconds on a
separate port. The load starts two seconds before the foreground UDP
probe and spans both phases. The script checks the overlap. CPU busy
percentage comes from WSL or Linux host counters across the measurement
window, including the background phase where present. It is shared by
both directions and includes other host activity.

In the fault scenario, 200 ms ping probes run independently in each
direction. After at least five initial replies per direction, the
controller removes the R2 eth2 address in the sandbox. It starts Ansible
one second after the change command returns. Ansible must detect and
repair only R2, then verify all 21 desired entries on each router.
The controller waits for stable two-way replies and two FULL neighbors
on R2 before running the normal traffic probes.

The event clock starts just before dispatch of the configuration change.
Detection is the first reported missing response or ICMP unreachable
message in either direction. Recovery is the later of the two third
consecutive replies following the interruption. Both include command
dispatch and probe sampling delay. The Ansible interval covers the entire
playbook including read-back. It is measured separately and can overlap
OSPF convergence. The fault rows in the traffic CSV describe service
after recovery. The outage trace is kept separately.

## Export

The launcher prints the UTC run directory under `data/raw/performance`.
Keep the original files private, including iPerf3 connection metadata.
Use an empty destination for CSV output.

```bash
read -r -p 'Run ID > ' id
python3 -m scripts.network.experiment_export "data/raw/performance/$id" "data/raw/export/$id"
```

The exporter re-reads ping traces, receiver records and recovery audits.
Incomplete runs fail validation. Each direction and scenario has five
observations. Summary statistics use the arithmetic mean and sample
standard deviation. Receiver goodput uses bytes multiplied by eight
divided by receiver seconds and one million. The per-trial loss
percentages are averaged with equal weights. Logged runs use UTC.
