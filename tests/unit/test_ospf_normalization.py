"""Regression tests for FRR's rendering of OSPF passive interfaces."""

from pathlib import Path
import unittest

from scripts.config_audit.compare_frr_config import normalize_config
from scripts.config_audit.compliance import evaluate_compliance
from scripts.config_audit.normalizer import normalize_frr_config


ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "reports/recovery/20261209-pre-reconcile-100342"


class TestOspfPassive(unittest.TestCase):
    def test_archived_lab_matches_all_three_targets(self):
        for device in ("R1", "R2", "R3"):
            with self.subTest(device=device):
                desired = (ROOT / "configs/desired/three-node" / device / "frr.conf")
                target = desired.read_text(encoding="utf-8")
                evidence = (SNAPSHOT / f"{device}-running-config.txt").read_text(
                    encoding="utf-8"
                )
                result = evaluate_compliance(
                    normalize_frr_config(target),
                    normalize_frr_config(evidence, evidence=True),
                )
                self.assertTrue(result.is_compliant)
                self.assertEqual(result.desired_sha256, result.actual_sha256)
                self.assertEqual(result.score, 100)
                self.assertEqual(result.total_changes, 0)
                self.assertEqual(normalize_config(target), normalize_config(evidence, True))

    def test_legacy_alias_keeps_its_source_line_and_other_order(self):
        desired = normalize_frr_config(
            "interface eth1\n description LAN\n ip ospf area 0\n"
            "router ospf\n passive-interface eth1\n"
        )
        actual = normalize_frr_config(
            "interface eth1\n ip ospf passive\n description LAN\n"
            " ip ospf area 0\nrouter ospf\n"
        )
        self.assertEqual(desired.entries, actual.entries)
        self.assertEqual(desired.entries[3].line_number, 5)
        self.assertEqual(actual.entries[3].line_number, 2)
        self.assertEqual(desired.entries[3].path, ("interface eth1",))

    def test_real_differences_are_not_suppressed(self):
        source = (SNAPSHOT / "R1-running-config.txt").read_text(encoding="utf-8")
        desired = normalize_frr_config(
            (ROOT / "configs/desired/three-node/R1/frr.conf").read_text(encoding="utf-8")
        )
        cases = {
            "removed": source.replace(" ip ospf passive\n", "", 1),
            "wrong interface": source.replace("interface eth1", "interface ethX"),
            "wrong domain": source.replace("domainname localdomain", "domainname lab"),
            "missing domain": source.replace("domainname localdomain\n", ""),
            "wrong area": source.replace("area 0.0.0.0", "area 0.0.0.1", 1),
            "order": source.replace(
                "log stdout\nservice integrated-vtysh-config",
                "service integrated-vtysh-config\nlog stdout",
            ),
            "duplicate": source.replace(" ip ospf passive", " ip ospf passive\n ip ospf passive", 1),
            "specific address": source.replace("ip ospf passive", "ip ospf passive 10.10.1.1", 1),
        }
        for case, changed in cases.items():
            with self.subTest(case=case):
                actual = normalize_frr_config(changed, evidence=True)
                result = evaluate_compliance(desired, actual)
                self.assertFalse(result.is_compliant)
                self.assertLess(result.score, 100)
                self.assertNotEqual(result.desired_sha256, result.actual_sha256)

    def test_passive_on_another_existing_interface_is_drift(self):
        base = "interface eth1\ninterface eth2\nrouter ospf\n"
        one = normalize_frr_config(base + " passive-interface eth1")
        two = normalize_frr_config(base + " passive-interface eth2")
        self.assertFalse(evaluate_compliance(one, two).is_compliant)

    def test_ambiguous_scopes_and_defaults_remain_literal(self):
        for config in (
            "interface eth1\nrouter ospf vrf red\n passive-interface eth1",
            "interface eth1 vrf red\nrouter ospf\n passive-interface eth1",
            "interface eth1\nrouter ospf\n passive-interface default\n passive-interface eth1",
            "interface eth1\nrouter ospf\n passive-interface eth1\n no passive-interface eth1",
            "interface eth1\ninterface eth1\nrouter ospf\n passive-interface eth1",
            "interface eth1\nrouter ospf\n passive-interface eth1\nrouter ospf 2",
            "interface eth1\n ip ospf passive\nrouter ospf\n passive-interface eth1",
            "router ospf\n passive-interface eth1",
        ):
            with self.subTest(config=config):
                entries = normalize_frr_config(config).entries
                self.assertIn("passive-interface eth1", [e.command for e in entries])
