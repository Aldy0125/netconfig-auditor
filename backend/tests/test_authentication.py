import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app


class TestAPIAuthentication(unittest.TestCase):

    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {"NETCONFIG_API_TOKEN": "test-private-token"},
        )
        self.env.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_private_endpoint_rejects_missing_token(self):
        response = self.client.get("/api/v1/devices")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json()["detail"],
            "Valid bearer authentication is required.",
        )

    def test_private_endpoint_rejects_invalid_token(self):
        response = self.client.get(
            "/api/v1/devices",
            headers={"Authorization": "Bearer wrong-token"},
        )

        self.assertEqual(response.status_code, 401)

    def test_private_endpoint_accepts_valid_token(self):
        response = self.client.get(
            "/api/v1/devices",
            headers={
                "Authorization": "Bearer test-private-token"
            },
        )

        self.assertEqual(response.status_code, 200)

    def test_public_health_does_not_require_token(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

    def test_public_summary_does_not_require_token(self):
        response = self.client.get("/api/public/summary")

        self.assertEqual(response.status_code, 200)

    def test_unconfigured_private_api_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.get("/api/v1/devices")

        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
