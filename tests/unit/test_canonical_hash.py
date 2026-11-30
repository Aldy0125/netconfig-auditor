"""Unit tests for canonical FRR configuration hashing."""

import unittest

from scripts.config_audit.canonical_hash import (
    CANONICAL_FORMAT_VERSION,
    canonical_payload,
    canonical_sha256,
)
from scripts.config_audit.normalizer import normalize_frr_config


class TestCanonicalHash(unittest.TestCase):

    def test_identical_configuration_produces_identical_hash(self):
        config_a = normalize_frr_config("hostname R1\n")
        config_b = normalize_frr_config("hostname R1\n")

        self.assertEqual(
            canonical_sha256(config_a),
            canonical_sha256(config_b),
        )

    def test_configuration_change_changes_hash(self):
        config_a = normalize_frr_config("hostname R1\n")
        config_b = normalize_frr_config("hostname R2\n")

        self.assertNotEqual(
            canonical_sha256(config_a),
            canonical_sha256(config_b),
        )

    def test_source_metadata_does_not_change_hash(self):
        config_a = normalize_frr_config(
            "hostname R1\n",
            source="desired",
        )
        config_b = normalize_frr_config(
            "hostname R1\n",
            source="actual",
        )

        self.assertEqual(
            canonical_sha256(config_a),
            canonical_sha256(config_b),
        )

    def test_command_order_changes_hash(self):
        config_a = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )
        config_b = normalize_frr_config(
            "log stdout\nhostname R1\n"
        )

        self.assertNotEqual(
            canonical_sha256(config_a),
            canonical_sha256(config_b),
        )

    def test_hash_is_valid_sha256_hexadecimal(self):
        config = normalize_frr_config("hostname R1\n")
        result = canonical_sha256(config)

        self.assertEqual(len(result), 64)
        self.assertTrue(
            all(char in "0123456789abcdef" for char in result)
        )

    def test_payload_contains_canonical_format_version(self):
        config = normalize_frr_config("hostname R1\n")
        payload = canonical_payload(config)

        self.assertTrue(
            payload.startswith(
                (CANONICAL_FORMAT_VERSION + "\n").encode("utf-8")
            )
        )


if __name__ == "__main__":
    unittest.main()
