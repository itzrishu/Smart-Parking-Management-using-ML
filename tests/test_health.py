import unittest
from unittest.mock import patch

import app as app_module


class HealthEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()

    def test_reports_healthy_application_and_database(self):
        with patch.object(app_module, "test_connection", return_value=True):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["application"], "ok")
        self.assertEqual(response.json["database"], "ok")
        self.assertTrue(response.json["checked_at"])

    def test_reports_database_failure_as_degraded(self):
        with patch.object(app_module, "test_connection", return_value=False):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["status"], "degraded")
        self.assertEqual(response.json["database"], "unavailable")


if __name__ == "__main__":
    unittest.main()