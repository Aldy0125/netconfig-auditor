"""Unit tests for configuration evidence loading."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.config_audit.evidence_loader import (
    EvidenceLoadError,
    load_configuration,
    load_desired_configuration,
    load_running_evidence,
)


class TestEvidenceLoader(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_desired_configuration(self):
        path = self.directory / "frr.conf"
        path.write_text("hostname R1\n", encoding="utf-8")

        result = load_desired_configuration(path)

        self.assertEqual(
            result.normalized.entries[0].command,
            "hostname R1",
        )
        self.assertFalse(result.is_evidence)

    def test_load_running_evidence(self):
        path = self.directory / "running-config.txt"
        path.write_text(
            "Run ID: TEST-001\n"
            "Device: R1\n"
            "Current configuration:\n"
            "hostname R1\n",
            encoding="utf-8",
        )

        result = load_running_evidence(path)

        self.assertEqual(
            result.normalized.entries[0].command,
            "hostname R1",
        )
        self.assertTrue(result.is_evidence)

    def test_raw_sha256_matches_file_bytes(self):
        path = self.directory / "frr.conf"
        content = b"hostname R1\n"
        path.write_bytes(content)

        result = load_desired_configuration(path)

        expected = hashlib.sha256(content).hexdigest()

        self.assertEqual(result.raw_sha256, expected)

    def test_file_size_is_recorded(self):
        path = self.directory / "frr.conf"
        content = b"hostname R1\n"
        path.write_bytes(content)

        result = load_desired_configuration(path)

        self.assertEqual(result.size_bytes, len(content))

    def test_missing_file_is_rejected(self):
        path = self.directory / "missing.conf"

        with self.assertRaises(EvidenceLoadError):
            load_desired_configuration(path)

    def test_directory_is_rejected(self):
        with self.assertRaises(EvidenceLoadError):
            load_desired_configuration(self.directory)

    def test_invalid_utf8_is_rejected(self):
        path = self.directory / "invalid.conf"
        path.write_bytes(b"\xff\xfe\xfd")

        with self.assertRaises(EvidenceLoadError):
            load_desired_configuration(path)

    def test_missing_evidence_marker_is_rejected(self):
        path = self.directory / "evidence.txt"
        path.write_text("hostname R1\n", encoding="utf-8")

        with self.assertRaises(EvidenceLoadError):
            load_running_evidence(path)

    def test_null_byte_is_rejected(self):
        path = self.directory / "invalid.conf"
        path.write_bytes(b"hostname R1\x00\n")

        with self.assertRaises(EvidenceLoadError):
            load_desired_configuration(path)

    def test_empty_desired_configuration_can_be_loaded(self):
        path = self.directory / "empty.conf"
        path.write_text("", encoding="utf-8")

        result = load_desired_configuration(path)

        self.assertEqual(len(result.normalized.entries), 0)
        self.assertEqual(result.size_bytes, 0)

    def test_invalid_evidence_argument_is_rejected(self):
        path = self.directory / "frr.conf"
        path.write_text("hostname R1\n", encoding="utf-8")

        with self.assertRaises(TypeError):
            load_configuration(path, evidence="yes")


if __name__ == "__main__":
    unittest.main()
