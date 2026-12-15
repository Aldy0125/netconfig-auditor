"""Parse measured receiver results and timestamped iputils ping records."""

import re
from statistics import mean


def replies(log):
    return [(float(t), int(seq), float(rtt)) for t, seq, rtt in re.findall(
        r"^\[([0-9.]+)\] \d+ bytes from \S+ icmp_seq=(\d+) .*?time=([0-9.]+) ms",
        log, re.MULTILINE,
    )]


def ping_result(log, count):
    points = replies(log)
    if not points or len({seq for _, seq, _ in points}) != len(points):
        raise ValueError("Missing or duplicated ping samples")
    if any(seq < 1 or seq > count for _, seq, _ in points):
        raise ValueError("Unexpected ping sequence")
    return {"rtt_ms": mean(rtt for _, _, rtt in points), "ping_replies": len(points),
            "ping_sent": count, "ping_loss_pct": 100 * (count - len(points)) / count}


def outage(log, start):
    """Observe the first missing reply and third consecutive reply after it."""
    missed = [(float(t), int(seq)) for t, seq in re.findall(
        r"^\[([0-9.]+)\] (?:no answer yet for|From \S+) icmp_seq=(\d+)", log, re.MULTILINE,
    ) if float(t) >= start]
    if not missed:
        raise ValueError("No missed probe after the fault")
    detected, first = missed[0]
    previous, streak = None, 0
    for t, seq, _ in replies(log):
        if t <= detected or seq <= first:
            continue
        streak = streak + 1 if previous == seq - 1 else 1
        previous = seq
        if streak == 3:
            return detected - start, t - start
    raise ValueError("No stable recovery")


def receiver(report, udp):
    if report.get("error"):
        raise ValueError(report["error"])
    result = report["end"]["sum_received"]
    if result["seconds"] <= 0 or result["bytes"] <= 0:
        raise ValueError("Missing received traffic")
    metrics = {"mbps": result["bytes"] * 8 / result["seconds"] / 1e6}
    if udp:
        metrics.update(jitter_ms=result["jitter_ms"], lost=result["lost_packets"],
                       packets=result["packets"], loss_pct=result["lost_percent"])
    return metrics
