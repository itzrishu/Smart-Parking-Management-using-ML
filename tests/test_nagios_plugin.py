import contextlib
import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError


PLUGIN_PATH = (
    Path(__file__).parents[1]
    / "devops"
    / "nagios"
    / "plugins"
    / "check_app_health.py"
)
PLUGIN_SPEC = importlib.util.spec_from_file_location("check_app_health", PLUGIN_PATH)
plugin = importlib.util.module_from_spec(PLUGIN_SPEC)
PLUGIN_SPEC.loader.exec_module(plugin)


class NagiosHealthPluginTests(unittest.TestCase):
    def run_plugin(self, response):
        output = io.StringIO()
        mocked_http = (
            {"side_effect": response}
            if isinstance(response, BaseException)
            else {"return_value": response}
        )
        with (
            patch.object(plugin, "urlopen", **mocked_http),
            patch.object(plugin.sys, "argv", ["check_app_health.py", "--component", "database"]),
            contextlib.redirect_stdout(output),
        ):
            result = plugin.main()
        return result, output.getvalue()

    def test_database_connected_returns_ok(self):
        response = io.BytesIO(json.dumps({"database": "ok"}).encode())
        result, output = self.run_plugin(response)

        self.assertEqual(result, 0)
        self.assertIn("OK - database is available", output)

    def test_database_unavailable_returns_critical(self):
        error = HTTPError(
            "http://127.0.0.1/health",
            503,
            "Service Unavailable",
            hdrs=None,
            fp=io.BytesIO(b'{"database":"unavailable"}'),
        )
        result, output = self.run_plugin(error)

        self.assertEqual(result, 2)
        self.assertIn("CRITICAL - database status is unavailable", output)

    def test_unreachable_endpoint_returns_critical(self):
        result, output = self.run_plugin(URLError("connection refused"))

        self.assertEqual(result, 2)
        self.assertIn("CRITICAL - health endpoint unavailable", output)


if __name__ == "__main__":
    unittest.main()