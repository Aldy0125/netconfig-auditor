"""Unit tests for secure approval file loading."""

import json
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from scripts.config_audit.models import (
    ConfigEntry,
    NormalizedConfig,
)

from scripts.config_audit.remediation import (
    build_remediation_plan,
)

from scripts.config_audit.remediation_policy import (
    RemediationPolicy,
)

from scripts.config_audit.remediation_approval import (
    ApprovalError,
    create_approval,
    load_approval,
    serialize_approval,
    verify_approval,
    write_approval,
)


class TestApprovalFileReader(unittest.TestCase):

    APPROVED_AT = "2026-11-30T12:00:00+00:00"

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.directory = Path(self.tempdir.name)
        self.path = self.directory / "approval.json"

        policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
            }),
        )

        desired = NormalizedConfig(
            entries=(
                ConfigEntry(path=(), command="hostname R1"),
            )
        )

        actual = NormalizedConfig(
            entries=(
                ConfigEntry(path=(), command="hostname OLD"),
            )
        )

        self.plan = build_remediation_plan(
            desired,
            actual,
            policy,
        )

        self.approval = create_approval(
            self.plan,
            device="R1",
            run_id="FILE-TEST-001",
            approved_by="operator-test",
            ttl_minutes=15,
            approved_at=self.APPROVED_AT,
        )

        write_approval(self.approval, self.path)

    def tearDown(self):
        self.tempdir.cleanup()

    def payload(self):
        return json.loads(
            serialize_approval(self.approval)
        )

    def write_payload(self, payload):
        self.path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def test_load_valid_approval(self):
        self.assertEqual(
            load_approval(self.path),
            self.approval,
        )

    def test_loaded_approval_can_be_verified(self):
        loaded = load_approval(self.path)

        self.assertTrue(
            verify_approval(
                loaded,
                self.plan,
                device="R1",
                run_id="FILE-TEST-001",
                now="2026-11-30T12:00:30+00:00",
            )
        )

    def test_invalid_json_is_rejected(self):
        self.path.write_text("{invalid", encoding="utf-8")

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_duplicate_json_keys_are_rejected(self):
        self.path.write_text(
            '{"device":"R1","device":"R2"}',
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "Duplicate JSON keys",
        ):
            load_approval(self.path)

    def test_non_object_json_is_rejected(self):
        self.path.write_text("[]", encoding="utf-8")

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_unknown_field_is_rejected(self):
        payload = self.payload()
        payload["unexpected"] = "value"
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_missing_field_is_rejected(self):
        payload = self.payload()
        del payload["approved_by"]
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_unsupported_schema_is_rejected(self):
        payload = self.payload()
        payload["schema_version"] = "9.0"
        self.write_payload(payload)

        with self.assertRaisesRegex(
            ApprovalError,
            "Unsupported approval schema",
        ):
            load_approval(self.path)

    def test_invalid_hash_is_rejected(self):
        payload = self.payload()
        payload["plan_sha256"] = "A" * 64
        self.write_payload(payload)

        with self.assertRaisesRegex(
            ApprovalError,
            "Invalid plan_sha256",
        ):
            load_approval(self.path)

    def test_invalid_field_type_is_rejected(self):
        payload = self.payload()
        payload["approved_by"] = ["operator"]
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_naive_timestamp_is_rejected(self):
        payload = self.payload()
        payload["approved_at"] = "2026-11-30T12:00:00"
        self.write_payload(payload)

        with self.assertRaisesRegex(
            ApprovalError,
            "timezone",
        ):
            load_approval(self.path)

    def test_non_utc_timestamp_is_rejected(self):
        payload = self.payload()
        payload["approved_at"] = "2026-11-30T12:00:00+07:00"
        payload["expires_at"] = "2026-11-30T12:15:00+07:00"
        self.write_payload(payload)

        with self.assertRaisesRegex(
            ApprovalError,
            "UTC",
        ):
            load_approval(self.path)

    def test_expiry_before_approval_is_rejected(self):
        payload = self.payload()
        payload["expires_at"] = "2026-11-30T11:59:00+00:00"
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_ttl_below_minimum_is_rejected(self):
        payload = self.payload()
        payload["expires_at"] = "2026-11-30T12:00:59+00:00"
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_ttl_above_maximum_is_rejected(self):
        payload = self.payload()
        payload["expires_at"] = "2026-11-30T13:00:01+00:00"
        self.write_payload(payload)

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_symlink_is_rejected(self):
        link = self.directory / "approval-link.json"
        link.symlink_to(self.path)

        with self.assertRaises(ApprovalError):
            load_approval(link)

    def test_directory_is_rejected(self):
        with self.assertRaises(ApprovalError):
            load_approval(self.directory)

    def test_oversized_file_is_rejected(self):
        self.path.write_bytes(b"x" * (64 * 1024 + 1))

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_invalid_utf8_is_rejected(self):
        self.path.write_bytes(b"\xff\xfe\xfa")

        with self.assertRaises(ApprovalError):
            load_approval(self.path)

    def test_verify_rejects_ttl_above_maximum(self):
        tampered = replace(
            self.approval,
            expires_at="2026-11-30T13:00:01+00:00",
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "lifetime",
        ):
            verify_approval(
                tampered,
                self.plan,
                device="R1",
                run_id="FILE-TEST-001",
                now="2026-11-30T12:00:30+00:00",
            )

    def test_verify_rejects_non_utc_timestamps(self):
        tampered = replace(
            self.approval,
            approved_at="2026-11-30T12:00:00+07:00",
            expires_at="2026-11-30T12:15:00+07:00",
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "UTC",
        ):
            verify_approval(
                tampered,
                self.plan,
                device="R1",
                run_id="FILE-TEST-001",
                now="2026-11-30T12:00:30+00:00",
            )

    def test_verify_rejects_malformed_hash(self):
        tampered = replace(
            self.approval,
            plan_sha256="invalid",
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "Invalid plan_sha256",
        ):
            verify_approval(
                tampered,
                self.plan,
                device="R1",
                run_id="FILE-TEST-001",
                now="2026-11-30T12:00:30+00:00",
            )


if __name__ == "__main__":
    unittest.main()
