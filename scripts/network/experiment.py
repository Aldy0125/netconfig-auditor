"""Measure the disconnected five-container lab created by performance_lab.sh."""

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

from scripts.network.experiment_metrics import outage, ping_result, receiver, replies
from scripts.network.three_node import identify


def command(node, *args, timeout=30):
    return sp.run(["docker", "exec", node, *args], check=True, capture_output=True,
                  text=True, timeout=timeout).stdout


def record(path, obj):
    with path.open("x") as fp:
        json.dump(obj, fp, indent=2, allow_nan=False)
        fp.write("\n")


def apply(folder, changed):
    start = time.monotonic()
    with (folder / "apply.log").open("x") as log:
        sp.run(["ansible-playbook", "-i", "ansible/inventory/three-node.yml",
                "ansible/playbooks/configure_three_node.yml",
                "-e", "nca_lab=sandbox", "-e", "nca_mode=apply"],
               stdout=log, stderr=sp.STDOUT, timeout=75, check=True)
    duration = time.monotonic() - start
    log = (folder / "apply.log").read_text()
    stamp = re.search(r"(\d+T\d+Z) sandbox R1 matched", log)[1]
    path = Path("data/raw/three-node/sandbox") / stamp / "summary.csv"
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    attempted = {x["device"] for x in rows if x["attempted"] == "True"}
    if attempted != changed or len(rows) != 3 or any(x["matched"] != "21" for x in rows):
        raise ValueError("Unexpected configuration state")
    (folder / "audit.csv").write_bytes(path.read_bytes())
    return duration


def cpu():
    fields = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    return sum(fields), fields[3] + fields[4]


def traffic(host, destination, kind, folder):
    args = {"tcp": ["-t", "4"], "udp": ["-u", "-b", "5M", "-l", "1200", "-t", "5"],
            "background": ["-u", "-b", "20M", "-l", "1200", "-t", "16", "-p", "5202"]}
    begin = time.time()
    raw = command(host, "iperf3", "-c", destination, "-J", *args[kind])
    (folder / (kind + ".json")).write_text(raw)
    report = json.loads(raw)
    stats = receiver(report, kind != "tcp")
    if kind == "background":
        stats["sent_mbps"] = report["end"]["sum_sent"]["bits_per_second"] / 1e6
    return dict(stats, begin=begin, end=time.time())


def probe(host, destination, folder):
    raw = command(host, "ping", "-n", "-D", "-i", "0.1", "-c", "42", "-W", "1", destination)
    (folder / "rtt.log").write_text(raw)
    return ping_result(raw, 42)


def measure(paths, loaded):
    before = cpu()
    results = {key: {} for key in paths}
    with ThreadPoolExecutor(max_workers=6) as pool:
        def jobs(kind):
            return {k: pool.submit(traffic, host, target, kind, folder)
                    for k, (host, target, folder) in paths.items()}
        bg = jobs("background") if loaded else {}
        if loaded:
            time.sleep(2)
        udp = jobs("udp")
        time.sleep(0.35)
        pings = {key: pool.submit(probe, *args) for key, args in paths.items()}
        for key in paths:
            results[key]["udp"] = udp[key].result()
            results[key].update(pings[key].result())
        tcp = jobs("tcp")
        for key in paths:
            results[key]["tcp"] = tcp[key].result()
        for key in bg:
            other = results[key]["background"] = bg[key].result()
            if other["begin"] >= results[key]["udp"]["begin"] or other["end"] <= results[key]["tcp"]["end"]:
                raise ValueError("Background traffic did not cover both probes")
    after = cpu()
    return {"directions": results, "cpu_busy_pct": 100 * (
        1 - (after[1] - before[1]) / (after[0] - before[0]))}


def wait_until(test, seconds):
    deadline = time.monotonic() + seconds
    while not test():
        if time.monotonic() >= deadline:
            raise TimeoutError("Lab did not reach the expected state")
        time.sleep(0.2)


def healthy(router):
    return command(router, "vtysh", "-c", "show ip ospf neighbor").count("Full/") == 2


def fault(paths, router, folder):
    probes = []
    def read(key):
        return (paths[key][2] / "outage.log").read_text()

    try:
        for host, target, directory in paths.values():
            with (directory / "outage.log").open("x") as log:
                probes.append((host, sp.Popen([
                    "docker", "exec", host, "sh", "-ec",
                    'echo $$ > /tmp/nca-ping.pid; exec ping -n -D -O -i 0.2 -c 600 "$1"',
                    "probe", target], stdout=log, stderr=sp.STDOUT)))
        wait_until(lambda: all(len(replies(read(k))) >= 5 for k in paths), 10)
        if identify("sandbox", "R2") != router:
            raise ValueError("Sandbox router changed")
        started = time.time()
        command(router, "vtysh", "-c", "configure terminal", "-c", "interface eth2",
                "-c", "no ip address 10.10.23.1/30")
        record(folder / "event.json", {"start": started, "command_returned": time.time()})
        time.sleep(1)
        elapsed = apply(folder, {"R2"})

        def stable():
            if any(proc.poll() is not None for _, proc in probes):
                raise RuntimeError("A recovery probe stopped before connectivity returned")
            try:
                for key in paths:
                    outage(read(key), started)
            except ValueError:
                return False
            return healthy(router)

        wait_until(stable, 70)
        timings = {k: outage(read(k), started) for k in paths}
        return {"detected_s": min(v[0] for v in timings.values()),
                "recovered_s": max(v[1] for v in timings.values()),
                "ansible_s": elapsed, "direction_times_s": timings}
    finally:
        for host, process in probes:
            if process.poll() is None:
                command(host, "sh", "-c", 'kill -INT "$(cat /tmp/nca-ping.pid)" || true')
            process.wait(timeout=8)


def run(h1, h2, router):
    if identify("sandbox", "R2") != router:
        raise ValueError("Expected the isolated router")
    for name, node in [("H1", h1), ("H2", h2)]:
        fmt = '{{.Name}} {{.HostConfig.NetworkMode}} {{index .Config.Labels "nca.sandbox"}}'
        meta = sp.check_output(["docker", "inspect", "-f", fmt, node], text=True)
        if meta.strip() != f"/nca-s3-check-{name} none stage3":
            raise ValueError("Expected isolated endpoints")
    root = Path("data/raw/performance") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    root.mkdir(parents=True)
    print(root)
    seconds = apply(root, {"R1", "R2", "R3"})
    wait_until(lambda: healthy(router), 60)
    endpoints = {"forward": (h1, "10.10.3.2"), "reverse": (h2, "10.10.1.2")}
    def ready():
        for node, target in endpoints.values():
            try:
                raw = command(node, "ping", "-D", "-n", "-c", "3", "-i", "0.2", "-W", "1", target)
                if len(replies(raw)) != 3:
                    return False
            except sp.CalledProcessError:
                return False
        return True
    wait_until(ready, 40)
    record(root / "setup.json", {"ansible_s": seconds, "qdisc": command(router, "tc", "qdisc", "show"),
                                 "iperf": command(h1, "iperf3", "--version").splitlines()[0]})
    scenarios = ["fault", "normal", "high"]
    for trial in range(1, 6):
        for scenario in scenarios:
            folder = root / f"{trial}-{scenario}"
            paths = {k: (*v, folder / k) for k, v in endpoints.items()}
            for _, _, directory in paths.values():
                directory.mkdir(parents=True)
            print("Starting", folder.name, datetime.now(timezone.utc).isoformat())
            if not healthy(router) or not ready():
                raise ValueError("Unhealthy baseline")
            result = {"trial": trial, "scenario": scenario}
            if scenario == "fault":
                result.update(fault(paths, router, folder))
                print("Recovery", result["recovered_s"])
            result.update(measure(paths, scenario == "high"))
            record(folder / "result.json", result)
            print("Complete", folder.name)
        scenarios = scenarios[1:] + scenarios[:1]


if __name__ == "__main__":
    os.umask(0o077)
    run(*sys.argv[1:])
