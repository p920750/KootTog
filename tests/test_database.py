"""Unit tests for backend.database module."""

import json
import os
import unittest
from pathlib import Path
import backend.database as db

TEST_DB_PATH = str(Path(__file__).resolve().parent / "test_koottog.db")


class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Clean test DB
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        db.init_db(TEST_DB_PATH)

    def tearDown(self):
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)

    def test_upsert_and_get_flag(self):
        variants = [{"value": "opt_a", "weight": 70}, {"value": "opt_b", "weight": 30}]
        flag = db.upsert_flag(
            name="new_ui",
            value="v2",
            enabled=True,
            is_multivariate=True,
            variants_json=json.dumps(variants),
            db_path=TEST_DB_PATH,
        )
        self.assertEqual(flag["name"], "new_ui")
        self.assertEqual(flag["value"], "v2")
        self.assertTrue(flag["enabled"])
        self.assertTrue(flag["is_multivariate"])
        self.assertEqual(json.loads(flag["variants_json"]), variants)
        self.assertIsNotNone(flag["updated_at"])

        fetched = db.get_flag_by_name("new_ui", db_path=TEST_DB_PATH)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["name"], "new_ui")
        self.assertEqual(fetched["value"], "v2")
        self.assertTrue(fetched["enabled"])
        self.assertEqual(json.loads(fetched["variants_json"]), variants)

    def test_upsert_update_existing(self):
        db.upsert_flag("button_color", "blue", enabled=False, db_path=TEST_DB_PATH)
        updated = db.upsert_flag(
            "button_color",
            "red",
            enabled=True,
            is_multivariate=True,
            variants_json='["red", "blue"]',
            db_path=TEST_DB_PATH,
        )
        self.assertEqual(updated["value"], "red")
        self.assertTrue(updated["enabled"])
        self.assertTrue(updated["is_multivariate"])
        self.assertEqual(updated["variants_json"], '["red", "blue"]')

        all_flags = db.get_all_flags(db_path=TEST_DB_PATH)
        self.assertEqual(len(all_flags), 1)

    def test_get_all_flags(self):
        db.upsert_flag("flag_b", "val_b", enabled=False, db_path=TEST_DB_PATH)
        db.upsert_flag("flag_a", "val_a", enabled=True, db_path=TEST_DB_PATH)
        flags = db.get_all_flags(db_path=TEST_DB_PATH)
        self.assertEqual(len(flags), 2)
        # Should be sorted by name ASC
        self.assertEqual(flags[0]["name"], "flag_a")
        self.assertEqual(flags[1]["name"], "flag_b")

    def test_delete_flag(self):
        db.upsert_flag("temp_flag", "tmp", enabled=True, db_path=TEST_DB_PATH)
        self.assertTrue(db.delete_flag("temp_flag", db_path=TEST_DB_PATH))
        self.assertIsNone(db.get_flag_by_name("temp_flag", db_path=TEST_DB_PATH))
        # Deleting non-existent flag returns False
        self.assertFalse(db.delete_flag("temp_flag", db_path=TEST_DB_PATH))

    def test_audit_logs_and_clear(self):
        log1 = db.add_audit_log("CREATE", "flag_x", "Initial creation", db_path=TEST_DB_PATH)
        log2 = db.add_audit_log("TOGGLE", "flag_x", "Enabled flag", db_path=TEST_DB_PATH)
        log3 = db.add_audit_log("CREATE", "flag_y", "Different flag", db_path=TEST_DB_PATH)

        self.assertEqual(log1["action"], "CREATE")
        self.assertEqual(log1["flag_name"], "flag_x")

        # Fetch all logs (newest first)
        logs = db.get_audit_logs(limit=10, db_path=TEST_DB_PATH)
        self.assertEqual(len(logs), 3)
        self.assertEqual(logs[0]["id"], log3["id"])

        # Fetch filtered by flag_name
        filtered = db.get_audit_logs(flag_name="flag_x", db_path=TEST_DB_PATH)
        self.assertEqual(len(filtered), 2)
        self.assertTrue(all(l["flag_name"] == "flag_x" for l in filtered))

        # Clear audit logs
        cleared_count = db.clear_audit_logs(db_path=TEST_DB_PATH)
        self.assertEqual(cleared_count, 3)
        self.assertEqual(len(db.get_audit_logs(db_path=TEST_DB_PATH)), 0)


if __name__ == "__main__":
    unittest.main()
