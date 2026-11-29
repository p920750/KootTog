"""Unit and integration tests for demo_app.py.

Verifies:
1. demo_app serves valid Neo-Brutalist HTML on GET /.
2. GET /api/flags returns dictionary of loaded flags.
3. Zero-restart dynamic hot-reloading: changes written to .env.koottog on disk
   are immediately reflected in subsequent HTTP requests without server restart.
"""

import os
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

import demo_app

TEST_ENV_FILE = str(Path(__file__).resolve().parent / ".env.test_demo")


class TestDemoApp(unittest.TestCase):
    def setUp(self):
        # Override env path to point to isolated test env file
        os.environ["KOOTTOG_ENV_PATH"] = TEST_ENV_FILE
        self.client = TestClient(demo_app.app)

        # Write clean baseline test flags
        with open(TEST_ENV_FILE, "w", encoding="utf-8") as f:
            f.write("FLAG_CHECKOUT_THEME=emerald\n")
            f.write("FLAG_SEARCH_V2=instant_search\n")
            f.write("FLAG_BETA_MODE=true\n")

    def tearDown(self):
        if os.path.exists(TEST_ENV_FILE):
            os.remove(TEST_ENV_FILE)
        if "KOOTTOG_ENV_PATH" in os.environ:
            del os.environ["KOOTTOG_ENV_PATH"]

    def test_demo_app_serves_html(self):
        """Test GET / returns 200 and renders demo consumer interface."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Demo Consumer App", resp.text)
        self.assertIn("FLAG_CHECKOUT_THEME", resp.text)
        self.assertIn("Emerald Growth", resp.text)
        self.assertIn("Instant AI Search V2", resp.text)
        self.assertIn("Beta Feature Active", resp.text)

    def test_demo_app_api_flags(self):
        """Test GET /api/flags returns JSON dictionary of current flags."""
        resp = self.client.get("/api/flags")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("flags", data)
        self.assertEqual(data["flags"].get("FLAG_CHECKOUT_THEME"), "emerald")
        self.assertEqual(data["flags"].get("FLAG_SEARCH_V2"), "instant_search")

    def test_dynamic_hot_reloading_without_restart(self):
        """Verify modifying the .env file on disk immediately changes the rendered UI."""
        # 1. First request has emerald theme and active search
        resp1 = self.client.get("/")
        self.assertIn("Emerald Growth", resp1.text)
        self.assertIn("Instant AI Search V2", resp1.text)

        # 2. Mutate the .env file on disk to simulate KootTog updating it
        with open(TEST_ENV_FILE, "w", encoding="utf-8") as f:
            f.write("FLAG_CHECKOUT_THEME=purple\n")
            f.write("FLAG_SEARCH_V2=false\n")
            f.write("FLAG_BETA_MODE=false\n")

        # 3. Second request to GET / without restarting demo_app
        resp2 = self.client.get("/")
        self.assertEqual(resp2.status_code, 200)
        # Theme should now be Royal Purple
        self.assertIn("Royal Purple", resp2.text)
        self.assertNotIn("Emerald Growth", resp2.text)
        # Search V2 should now be disabled
        self.assertNotIn("Instant AI Search V2", resp2.text)
        self.assertNotIn("Beta Feature Active", resp2.text)

        # 4. Mutate again to Amber / Yellow
        with open(TEST_ENV_FILE, "w", encoding="utf-8") as f:
            f.write("FLAG_CHECKOUT_THEME=amber\n")

        resp3 = self.client.get("/")
        self.assertEqual(resp3.status_code, 200)
        self.assertIn("Cyber Amber", resp3.text)


if __name__ == "__main__":
    unittest.main()
