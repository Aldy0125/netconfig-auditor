import unittest

from fastapi.testclient import TestClient
from backend.app.main import app


class TestHealthEndpoint(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_returns_expected_payload(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "netconfig-auditor-api",
            },
        )
        self.assertTrue(
            response.headers["content-type"].startswith(
                "application/json"
            )
        )


if __name__ == "__main__":
    unittest.main()
