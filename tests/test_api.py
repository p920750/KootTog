"""API Integration Tests for KootTog FastAPI backend.

Tests all REST endpoints using FastAPI's TestClient:
- GET / (Static frontend)
- POST, GET, DELETE /api/flags
- GET, DELETE /api/audit
- GET /api/env-preview
- POST /api/sync (mocked success and error resilience)
"""

import os
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from backend.main import app
import backend.database as db
import backend.sync as sync_engine

TEST_DB_PATH = str(Path(__file__).resolve().parent / "test_api_koottog.db")
TEST_ENV_PATH = str(Path(__file__).resolve().parent / ".env.test_api")


class TestKootTogAPI(unittest.TestCase):
    def setUp(self):
        # Override database and env paths for isolated testing
        db.DEFAULT_DB_PATH = TEST_DB_PATH
        sync_engine.DEFAULT_ENV_FILEPATH = TEST_ENV_PATH

        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        if os.path.exists(TEST_ENV_PATH):
            os.remove(TEST_ENV_PATH)

        db.init_db(TEST_DB_PATH)
        self.client = TestClient(app)

    def tearDown(self):
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        if os.path.exists(TEST_ENV_PATH):
            os.remove(TEST_ENV_PATH)

    def test_page_routes(self):
        """Test that HTML frontend routes serve valid HTML pages."""
        for path in ["/", "/index.html"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertIn("KootTog", resp.text)
            self.assertIn("Dashboard", resp.text)

        for path in ["/simulator", "/simulator.html"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertIn("KootTog", resp.text)
            self.assertIn("Simulator", resp.text)

        for path in ["/audit", "/audit.html"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertIn("KootTog", resp.text)
            self.assertIn("Audit", resp.text)

        # Test config.js route
        config_resp = self.client.get("/config.js")
        self.assertEqual(config_resp.status_code, 200)
        self.assertIn("window.API_BASE_URL", config_resp.text)

        # Test mounted store route
        store_resp = self.client.get("/store/")
        self.assertEqual(store_resp.status_code, 200)
        self.assertIn("Store", store_resp.text)

    def test_health_check(self):
        """Test that /health returns healthy status for uptime pingers."""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok", "service": "koottog-backend"})

    def test_flag_crud_lifecycle(self):
        """Test create, override, get, and delete flag endpoints."""
        # 1. Initial list should be empty
        resp = self.client.get("/api/flags")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(len(data["flags"]), 0)

        # 2. Create flag
        create_payload = {
            "name": "dark_mode",
            "value": "v1",
            "enabled": True,
            "is_multivariate": False,
        }
        resp = self.client.post("/api/flags", json=create_payload)
        self.assertEqual(resp.status_code, 200)
        created = resp.json()
        self.assertEqual(created["status"], "success")
        self.assertEqual(created["action"], "CREATE")
        self.assertEqual(created["flag"]["name"], "dark_mode")
        self.assertTrue(created["flag"]["enabled"])

        # 3. List flags should contain the new flag
        resp = self.client.get("/api/flags")
        self.assertEqual(len(resp.json()["flags"]), 1)

        # 4. Override existing flag
        override_payload = {
            "name": "dark_mode",
            "value": "v2",
            "enabled": False,
            "is_multivariate": True,
            "variants_json": '[{"variant": "v1"}, {"variant": "v2"}]',
        }
        resp = self.client.post("/api/flags", json=override_payload)
        self.assertEqual(resp.status_code, 200)
        overridden = resp.json()
        self.assertEqual(overridden["action"], "OVERRIDE")
        self.assertEqual(overridden["flag"]["value"], "v2")
        self.assertFalse(overridden["flag"]["enabled"])

        # 5. Delete flag
        resp = self.client.delete("/api/flags/dark_mode")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("deleted successfully", resp.json()["message"])

        # 6. Delete again should return 404
        resp = self.client.delete("/api/flags/dark_mode")
        self.assertEqual(resp.status_code, 404)

    def test_audit_logs_and_clear(self):
        """Test audit trail logging and clearing endpoints."""
        # Create a flag to trigger audit entry
        self.client.post("/api/flags", json={"name": "test_audit", "enabled": True})

        # Fetch audit logs
        resp = self.client.get("/api/audit")
        self.assertEqual(resp.status_code, 200)
        logs = resp.json()["logs"]
        self.assertGreaterEqual(len(logs), 1)
        self.assertEqual(logs[0]["flag_name"], "test_audit")

        # Clear audit logs
        resp = self.client.delete("/api/audit")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(resp.json()["deleted_count"], 1)

        # Audit logs should now be empty
        resp = self.client.get("/api/audit")
        self.assertEqual(len(resp.json()["logs"]), 0)

    def test_env_preview(self):
        """Test that /api/env-preview returns formatted environment variables."""
        self.client.post(
            "/api/flags",
            json={"name": "hero_banner", "value": "spring_sale", "enabled": True},
        )
        resp = self.client.get("/api/env-preview")
        self.assertEqual(resp.status_code, 200)
        content = resp.json()["content"]
        self.assertIn("FLAG_HERO_BANNER=spring_sale", content)

    @patch("backend.sync.requests.get")
    def test_sync_from_flagsmith_mock_success(self, mock_get):
        """Test /api/sync with mocked Flagsmith REST API response."""
        # Simulate realistic Flagsmith response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {
                "id": 101,
                "feature": {"name": "search_v2", "type": "FLAG"},
                "enabled": True,
                "feature_state_value": "instant_search",
                "multivariate_feature_state_values": [],
            },
            {
                "id": 102,
                "feature": {"name": "checkout_theme", "type": "MULTIVARIATE"},
                "enabled": True,
                "feature_state_value": "blue",
                "multivariate_feature_state_values": [
                    {"value": "blue", "percentage_allocation": 50},
                    {"value": "green", "percentage_allocation": 50},
                ],
            },
        ]
        mock_get.return_value = mock_response

        payload = {
            "api_url": "http://localhost:8000/api/v1",
            "api_key": "fs_test_secret_key_123",
        }
        resp = self.client.post("/api/sync", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["count"], 2)

        # Verify flags saved in SQLite
        flags_resp = self.client.get("/api/flags")
        flag_names = [f["name"] for f in flags_resp.json()["flags"]]
        self.assertIn("search_v2", flag_names)
        self.assertIn("checkout_theme", flag_names)

        # Verify SYNC audit log
        audit_resp = self.client.get("/api/audit")
        actions = [l["action"] for l in audit_resp.json()["logs"]]
        self.assertIn("SYNC", actions)

    @patch("backend.sync.requests.get")
    def test_sync_from_flagsmith_error_handling(self, mock_get):
        """Test /api/sync gracefully handles connection failure with HTTP 502."""
        mock_get.side_effect = Exception("Failed to connect to host (Connection Refused)")

        payload = {
            "api_url": "http://invalid-host:8000/api/v1",
            "api_key": "dummy_key",
        }
        resp = self.client.post("/api/sync", json=payload)
        self.assertEqual(resp.status_code, 502)
        self.assertIn("Flagsmith connection/sync error", resp.json()["detail"])


if __name__ == "__main__":
    unittest.main()
