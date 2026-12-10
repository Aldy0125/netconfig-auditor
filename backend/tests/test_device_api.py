import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app, require_api_token


class TestDeviceAPI(unittest.TestCase):

    def setUp(self):
        app.dependency_overrides[require_api_token] = lambda: None
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manifest_path = Path(self.temp_dir.name) / "devices.json"

        self.had_previous_path = hasattr(
            app.state, "device_manifest_path"
        )
        self.previous_path = getattr(
            app.state, "device_manifest_path", None
        )

        app.state.device_manifest_path = self.manifest_path

        self.client = TestClient(
            app,
            raise_server_exceptions=False,
        )

    def tearDown(self):
        app.dependency_overrides.pop(require_api_token, None)
        self.client.close()

        if self.had_previous_path:
            app.state.device_manifest_path = self.previous_path
        else:
            del app.state.device_manifest_path

        self.temp_dir.cleanup()

    def sample_devices(self):
        return [
            {
                "name": "R1",
                "device_type": "frr",
                "management_ip": "172.20.20.5",
                "router_id": "10.255.0.1",
                "interfaces": [
                    {"name": "eth1", "ipv4_address": "10.10.1.1/24"},
                    {"name": "eth2", "ipv4_address": "10.10.12.1/30"},
                    {"name": "lo", "ipv4_address": "10.255.0.1/32"},
                ],
                "ospf": {
                    "enabled": True,
                    "networks": [
                        {"prefix": "10.10.1.0/24", "area": "0"},
                        {"prefix": "10.10.12.0/30", "area": "0"},
                        {"prefix": "10.255.0.1/32", "area": "0"},
                    ],
                },
            },
            {
                "name": "R2",
                "device_type": "frr",
                "management_ip": "172.20.20.6",
                "router_id": "10.255.0.2",
                "interfaces": [
                    {"name": "eth1", "ipv4_address": "10.10.12.2/30"},
                    {"name": "eth2", "ipv4_address": "10.10.23.1/30"},
                    {"name": "lo", "ipv4_address": "10.255.0.2/32"},
                ],
                "ospf": {
                    "enabled": True,
                    "networks": [
                        {"prefix": "10.10.12.0/30", "area": "0"},
                        {"prefix": "10.10.23.0/30", "area": "0"},
                        {"prefix": "10.255.0.2/32", "area": "0"},
                    ],
                },
            },
            {
                "name": "R3",
                "device_type": "frr",
                "management_ip": "172.20.20.7",
                "router_id": "10.255.0.3",
                "interfaces": [
                    {"name": "eth1", "ipv4_address": "10.10.23.2/30"},
                    {"name": "eth2", "ipv4_address": "10.10.3.1/24"},
                    {"name": "lo", "ipv4_address": "10.255.0.3/32"},
                ],
                "ospf": {
                    "enabled": True,
                    "networks": [
                        {"prefix": "10.10.23.0/30", "area": "0"},
                        {"prefix": "10.10.3.0/24", "area": "0"},
                        {"prefix": "10.255.0.3/32", "area": "0"},
                    ],
                },
            },
        ]

    def write_manifest(self, devices=None):
        payload = {
            "schema_version": "1.0",
            "devices": (
                self.sample_devices() if devices is None else devices
            ),
        }

        self.manifest_path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def test_list_returns_three_declared_routers(self):
        self.write_manifest()

        response = self.client.get("/api/v1/devices")

        self.assertEqual(response.status_code, 200)

        payload = response.json()

        self.assertEqual(payload["total"], 3)
        self.assertEqual(
            [item["name"] for item in payload["items"]],
            ["R1", "R2", "R3"],
        )

        for item in payload["items"]:
            self.assertEqual(item["device_type"], "frr")
            self.assertEqual(item["connection_status"], "unknown")
            self.assertEqual(item["data_source"], "declared_manifest")

    def test_detail_returns_complete_device_configuration(self):
        self.write_manifest()

        response = self.client.get("/api/v1/devices/R1")

        self.assertEqual(response.status_code, 200)

        payload = response.json()

        self.assertEqual(payload["name"], "R1")
        self.assertEqual(payload["management_ip"], "172.20.20.5")
        self.assertEqual(payload["router_id"], "10.255.0.1")
        self.assertEqual(len(payload["interfaces"]), 3)
        self.assertEqual(payload["interfaces"][0]["name"], "eth1")
        self.assertEqual(payload["interfaces"][0]["ipv4_address"], "10.10.1.1/24")
        self.assertTrue(payload["ospf"]["enabled"])
        self.assertEqual(len(payload["ospf"]["networks"]), 3)
        self.assertEqual(payload["connection_status"], "unknown")

    def test_detail_returns_not_found_for_unknown_device(self):
        self.write_manifest()

        response = self.client.get("/api/v1/devices/R99")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Device not found.",
        )

    def test_list_handles_empty_manifest(self):
        self.write_manifest(devices=[])

        response = self.client.get("/api/v1/devices")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"items": [], "total": 0},
        )

    def test_invalid_manifest_returns_server_error(self):
        self.manifest_path.write_text(
            "{invalid json",
            encoding="utf-8",
        )

        response = self.client.get("/api/v1/devices")

        self.assertEqual(response.status_code, 500)

    def test_manifest_credentials_are_not_exposed(self):
        devices = self.sample_devices()
        devices[0]["ansible_password"] = "test-only-password"
        devices[0]["api_key"] = "test-only-api-key"

        self.write_manifest(devices=devices)

        response = self.client.get("/api/v1/devices/R1")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("test-only-password", response.text)
        self.assertNotIn("test-only-api-key", response.text)
        self.assertNotIn("ansible_password", response.text)
        self.assertNotIn("api_key", response.text)


if __name__ == "__main__":
    unittest.main()
