"""Offline checks for parsing ping, detecting interruptions and receiver rates."""

import unittest

from scripts.network.experiment_export import describe, summary
from scripts.network.experiment_metrics import outage, ping_result, receiver


def reply(stamp, seq, rtt=0.2):
    return f"[{stamp}] 64 bytes from 10.10.3.2: icmp_seq={seq} ttl=61 time={rtt} ms\n"


class MetricTests(unittest.TestCase):
    def test_ping_reports_packet_loss_and_mean_delivered_rtt(self):
        data = ping_result(reply(1, 1, 1) + reply(2, 3, 3), 4)
        self.assertEqual(data["ping_loss_pct"], 50)
        self.assertEqual(data["rtt_ms"], 2)

    def test_empty_duplicate_and_out_of_range_probes_fail(self):
        for log in ("", reply(1, 1) * 2, reply(1, 43)):
            with self.assertRaises(ValueError):
                ping_result(log, 42)

    def test_three_consecutive_responses_required_after_fault(self):
        log = ("[10.1] no answer yet for icmp_seq=1\n" + reply(12, 2)
               + "[13] From 10.10.1.1 icmp_seq=3 Destination Net Unreachable\n"
               + reply(14, 4) + reply(15, 5) + reply(16, 6))
        self.assertEqual(outage(log, 12.5), (0.5, 3.5))
        self.assertEqual(outage(log, 10)[1], 6)

    def test_no_recovery_without_fault_and_three_replies(self):
        for log in (reply(11, 1) + reply(12, 2) + reply(13, 3),
                    "[10] no answer yet for icmp_seq=3\n" + reply(11, 4) + reply(12, 5)):
            with self.assertRaises(ValueError):
                outage(log, 9)

    def test_throughput_uses_receiver_byte_count(self):
        result = {"end": {"sum_sent": {"bits_per_second": 3e6},
                          "sum_received": {"bytes": 250000, "seconds": 2}}}
        self.assertEqual(receiver(result, False), {"mbps": 1.0})

    def test_udp_uses_receiver_jitter_and_loss(self):
        result = {"end": {"sum_received": {"bytes": 250000, "seconds": 2, "jitter_ms": 0.12,
                                            "packets": 50, "lost_packets": 1, "lost_percent": 2}}}
        self.assertEqual(receiver(result, True)["loss_pct"], 2)
        self.assertEqual(receiver(result, True)["jitter_ms"], 0.12)

    def test_failed_traffic_is_never_replaced_with_zero(self):
        for result in ({"error": "no result"}, {"end": {"sum_received": {"bytes": 0, "seconds": 3}}}):
            with self.assertRaises(ValueError):
                receiver(result, False)

    def test_no_incomplete_experiment_summary(self):
        with self.assertRaises(ValueError):
            describe([1, 2, 3, 4])
        with self.assertRaises(ValueError):
            summary([], [])

    def test_statistics_use_sample_deviation(self):
        stats = describe([1, 2, 3, 4, 5])
        self.assertEqual(stats["mean"], 3)
        self.assertAlmostEqual(stats["sample_sd"], 2.5 ** 0.5)

    def test_first_unreachable_is_a_detection_event(self):
        trace = "[10.5] From 10.10.1.1 icmp_seq=4 Destination Net Unreachable\n"
        trace += reply(11, 5) + reply(12, 6) + reply(13, 7)
        self.assertEqual(outage(trace, 10), (0.5, 3))
