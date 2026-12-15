"""Exercise the controller without requiring Docker or changing any routers."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.config_audit.history import AuditHistoryRepository, unique_runs
from scripts.network import three_node as lab


ROOT = Path(__file__).resolve().parents[2]
RUN = "20261215T142801013616Z"
CONTAINER = "a" * 64


def desired(node):
    return (ROOT / "configs/desired/three-node" / node / "frr.conf").read_text(encoding="utf-8")


def snapshot(node):
    path = ROOT / "reports/recovery/20261209-pre-reconcile-100342"
    return (path / f"{node}-running-config.txt").read_text(encoding="utf-8")


class ThreeNodeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        mock = patch.object(lab, "docker")
        self.docker = mock.start()
        self.addCleanup(mock.stop)

    def inspect(self, device="R1", phase="preview", running=None, sandbox=False):
        name = "sandbox" if sandbox else "live"
        network = "none stage3" if sandbox else "clab nca-three-node"
        self.docker.side_effect = [
            f"{CONTAINER} true {device} {lab.IMAGE} {device} {network}",
            "mgmtd zebra ospfd", "", "FRRouting 10.7.1_git",
            running if running is not None else snapshot(device),
        ]
        return lab.inspect_node(name, device, RUN, phase, desired(device), CONTAINER)

    def test_check_mode_is_read_only(self):
        result = self.inspect()
        self.assertTrue(result["compliant"])
        self.assertFalse(result["can_merge"])
        self.assertEqual(list(Path.cwd().iterdir()), [])
        for call in self.docker.call_args_list[1:]:
            self.assertIn(CONTAINER, call.args)
            self.assertTrue("-C" in call.args or call.args[-1].startswith("show "))

    def test_live_reports_preserve_three_devices_and_integrity(self):
        for device in lab.DEVICES:
            self.inspect(device, "before")
            self.inspect(device, "after")
            path = Path("reports/three-node") / device / f"{RUN}.json"
            report = json.loads(path.read_text(encoding="utf-8"))
            data = Path(report["audit"]["evidence_source"]).read_bytes()
            self.assertEqual(data, snapshot(device).encode("utf-8"))
            self.assertEqual(report["evidence_integrity"]["raw_sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(report["configuration"]["exact_matches"], 21)
        records = unique_runs(AuditHistoryRepository("reports").list_records())
        self.assertEqual({(r.device, r.run_id) for r in records}, {(d, RUN) for d in lab.DEVICES})
        self.assertEqual(len(records), 3)

    def test_sandbox_is_excluded_from_history_and_refuses_overwrite(self):
        self.inspect(phase="after", sandbox=True)
        self.assertFalse(Path("reports").exists())
        with self.assertRaises(FileExistsError):
            self.inspect(phase="after", sandbox=True)

    def test_merge_only_when_commands_are_missing(self):
        original = snapshot("R1")
        partial = original.replace(" ip ospf passive\n", "", 1)
        plan = self.inspect(running=partial)
        self.assertFalse(plan["compliant"])
        self.assertTrue(plan["can_merge"])
        for conflict in (
            partial.replace("description H1-LAN", "description OTHER"),
            partial.replace("log stdout", "log stdout\nlog stdout"),
            partial.replace("log stdout\nservice integrated-vtysh-config",
                            "service integrated-vtysh-config\nlog stdout"),
        ):
            self.assertFalse(self.inspect(running=conflict)["can_merge"])

    def test_drift_is_recorded_after_incomplete_apply(self):
        incomplete = snapshot("R2").replace(" ip ospf area 0.0.0.0\n", "")
        result = self.inspect("R2", "after", incomplete)
        self.assertFalse(result["compliant"])
        self.assertGreater(result["changes"], 0)
        self.assertEqual(AuditHistoryRepository("reports").list_records()[0].status, "drift")

    def test_incomplete_or_wrong_evidence_is_rejected(self):
        for running in (snapshot("R1").split("end")[0], snapshot("R2"), ""):
            with self.assertRaises(ValueError):
                self.inspect(phase="audit", running=running)
        self.assertFalse(Path("reports").exists())

    def test_invalid_target_or_run_never_contacts_docker(self):
        for candidate in (desired("R3"), desired("R1").replace(" ip ospf passive", ""),
                          desired("R1") + "\nwrite memory\n"):
            with self.assertRaises(ValueError):
                lab.inspect_node("live", "R1", RUN, "audit", candidate)
        with self.assertRaises(ValueError):
            lab.inspect_node("live", "R1", "../", "audit", desired("R1"))
        self.docker.assert_not_called()

    def test_wrong_container_or_replaced_id_is_rejected(self):
        valid = f"{CONTAINER} true R1 {lab.IMAGE} R1 clab nca-three-node"
        for metadata in (valid.replace("true", "false"), valid.replace("R1", "R3"),
                         valid.replace("clab", "none"), valid.replace(lab.IMAGE, "unknown"), valid):
            self.docker.reset_mock()
            self.docker.return_value = metadata
            with self.assertRaises(ValueError):
                lab.inspect_node("live", "R1", RUN, "after", desired("R1"), "b" * 64)
            self.assertEqual(self.docker.call_count, 1)

    def test_missing_daemon_and_invalid_syntax_stop_collection(self):
        meta = f"{CONTAINER} true R1 {lab.IMAGE} R1 clab nca-three-node"
        self.docker.side_effect = [meta, "zebra"]
        with self.assertRaises(ValueError):
            lab.inspect_node("live", "R1", RUN, "before", desired("R1"))
        self.docker.side_effect = [meta, "zebra ospfd", subprocess.CalledProcessError(2, "vtysh")]
        with self.assertRaises(subprocess.CalledProcessError):
            lab.inspect_node("live", "R1", RUN, "before", desired("R1"))
        self.assertFalse(Path("data").exists())
