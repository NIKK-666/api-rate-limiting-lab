import unittest
from unittest.mock import patch

import patched_api


class PatchedApiTests(unittest.TestCase):
    def setUp(self):
        patched_api.rate_store.clear()
        patched_api.ip_tracker.clear()
        self.client = patched_api.app.test_client()

    def test_missing_user_id_is_rejected(self):
        response = self.client.post("/api/send-otp", json={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"error": "Missing user_id"})

    def test_user_limit_still_applies_when_forwarded_ip_changes(self):
        statuses = []
        for attempt in range(1, 5):
            response = self.client.post(
                "/api/send-otp",
                json={"user_id": "account@example.invalid"},
                headers={"X-Forwarded-For": f"192.0.2.{attempt}"},
            )
            statuses.append(response.status_code)

        self.assertEqual(statuses, [200, 200, 200, 429])

    def test_ip_limit_applies_across_distinct_accounts(self):
        statuses = []
        for attempt in range(1, 12):
            response = self.client.post(
                "/api/send-otp",
                json={"user_id": f"account-{attempt}@example.invalid"},
                headers={"X-Forwarded-For": "192.0.2.100"},
            )
            statuses.append(response.status_code)

        self.assertEqual(statuses, [200] * 10 + [429])

    def test_distributed_detector_flags_fourth_distinct_ip(self):
        results = [
            patched_api.is_distributed_anomaly(
                "account@example.invalid",
                f"192.0.2.{attempt}",
            )
            for attempt in range(1, 5)
        ]

        self.assertEqual(results, [False, False, False, True])

    def test_rate_limit_window_resets_after_expiration(self):
        with patch("patched_api.time.time", side_effect=[100.0, 160.0, 161.0]):
            self.assertFalse(patched_api.check_limit("test-key", limit=2, window=60))
            self.assertFalse(patched_api.check_limit("test-key", limit=2, window=60))
            self.assertFalse(patched_api.check_limit("test-key", limit=2, window=60))

        self.assertEqual(patched_api.rate_store["test-key"], [1, 161.0])


if __name__ == "__main__":
    unittest.main()
