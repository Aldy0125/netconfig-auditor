import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.experiments import ExperimentDataError


class TestPublicExperimentsAPI(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def test_public_experiment_returns_validated_metrics(self):
        response = self.client.get(
            "/api/public/experiments/normal-operation"
        )

        self.assertEqual(response.status_code, 200)

        payload = response.json()

        self.assertEqual(payload["experiment"], "normal-operation")
        self.assertEqual(payload["repetitions_per_direction"], 5)

        self.assertEqual(
            set(payload["protocols"]),
            {"tcp", "udp"},
        )

        self.assertEqual(
            payload["protocols"]["tcp"]["forward"]
                ["retransmissions_total"],
            157,
        )

        self.assertAlmostEqual(
            payload["protocols"]["udp"]["forward"]
                ["jitter_ms"]["mean"],
            0.04193,
            places=5,
        )

        self.assertNotIn("10.10.1.2", response.text)
        self.assertNotIn("10.10.3.2", response.text)
        self.assertNotIn("cookie", response.text)

    @patch(
        "backend.app.main.load_public_experiment",
        side_effect=ExperimentDataError("Internal evidence error"),
    )
    def test_unavailable_experiment_returns_sanitized_error(self, mocked):
        response = self.client.get(
            "/api/public/experiments/normal-operation"
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {
                "detail": "Experiment data is temporarily unavailable."
            },
        )


if __name__ == "__main__":
    unittest.main()
