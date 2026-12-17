import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app


class TestPrivateResponseSecurity(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"NETCONFIG_API_TOKEN": "local-test-token"})
        self.env.start()
        self.client = TestClient(app, raise_server_exceptions=False)

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_non_ascii_bearer_is_rejected_without_server_error(self):
        response = self.client.get(
            "/api/v1/devices",
            headers=[(b"Authorization", b"Bearer invalid-\xff")],
        )
        self.assertEqual(response.status_code, 401)

    def test_private_success_and_errors_prohibit_storage(self):
        cases = [
            ("/api/v1/devices", {}, 401),
            ("/api/v1/devices", {"Authorization": "Bearer local-test-token"}, 200),
            ("/api/v1/devices/no-such-device", {"Authorization": "Bearer local-test-token"}, 404),
            ("/api/v1/audits?limit=0", {"Authorization": "Bearer local-test-token"}, 422),
        ]
        for path, headers, status in cases:
            with self.subTest(path=path, status=status):
                response = self.client.get(path, headers=headers)
                self.assertEqual(response.status_code, status)
                self.assertIn("no-store", response.headers.get("cache-control", ""))

    def test_unconfigured_private_api_prohibits_storage(self):
        with patch.dict(os.environ, {"NETCONFIG_API_TOKEN": ""}):
            response = self.client.get("/api/v1/devices")
        self.assertEqual(response.status_code, 503)
        self.assertIn("no-store", response.headers.get("cache-control", ""))

    def test_public_health_policy_is_unchanged(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("cache-control", response.headers)
