"""Verify the supported CLI entry points and their shared account API."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bridge.cli import CliError, main  # noqa: E402


class CliAccountTests(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(patch("bridge.cli.LocalClient")).return_value
        self.client.port = 8765
        self.ensure = self.enterContext(patch("bridge.cli_account.ensure_backend"))

    def run_any(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = main(list(args))
        return result, out.getvalue(), err.getvalue()

    def test_oauth_uses_existing_backend_and_reports_verified_result(self):
        self.client.call.side_effect = [
            {"ok": True}, {"enabled": True, "oauth": ["azure"], "consent_version": "fixture"},
            {"attempt": "local-attempt"}, {"status": "pending"}, {"signed_in": True},
            {"error": "oauth_expired"}, {"ok": True},
        ]
        with patch("builtins.input", return_value="y"), patch("bridge.cli_account.sleep"):
            code, output, errors = self.run_any("login", "--provider", "microsoft")
        self.assertEqual((code, errors), (0, ""))
        self.assertIn("已登录 AnY 云账号", output)
        self.assertNotIn("local-attempt", output)
        self.ensure.assert_called_once_with(8765)
        self.client.call.assert_any_call("/api/cloud/account", {
            "action": "oauth_start", "provider": "azure", "consent": "fixture",
        })
        lease = self.client.call.call_args_list[0].args[1]
        self.assertEqual(lease["action"], "open")
        self.assertEqual(self.client.call.call_args_list[-1], call("/api/ui/session", {**lease, "action": "close"}))

    def test_email_verification_hides_code_and_requires_consent(self):
        self.client.call.side_effect = [
            {"ok": True}, {"enabled": True, "email": True, "consent_version": "fixture"},
            {"ok": True}, {"signed_in": True}, {"ok": True},
        ]
        with (patch("builtins.input", side_effect=["y", "a@example.test"]),
              patch("bridge.cli_account.sys.stdin.isatty", return_value=True),
              patch("bridge.cli_account.getpass", return_value="12345678")):
            code, output, errors = self.run_any("login", "--provider", "email")
        self.assertEqual((code, errors), (0, ""))
        self.assertNotIn("12345678", output)
        self.client.call.assert_any_call("/api/cloud/account", {
            "action": "email_verify", "consent": "fixture", "email": "a@example.test", "code": "12345678",
        })
        self.client.call.reset_mock()
        self.client.call.side_effect = [{"ok": True}, {"enabled": True, "email": True}, {"ok": True}]
        with patch("builtins.input", return_value="n"):
            self.assertEqual(self.run_any("login", "--provider", "email")[0], 1)
        self.assertEqual(self.client.call.call_args_list[1], call("/api/cloud/account", {"action": "capabilities"}))

    def test_devices_and_idempotent_logout(self):
        devices = {"devices": [{"id": "fixture", "name": "开发电脑"}], "limit": 3}
        self.client.call.side_effect = [devices, CliError("signed_out", 401), CliError("signed_out", 401)]
        code, output, errors = self.run_any("account", "devices")
        self.assertEqual((code, json.loads(output), errors), (0, devices, ""))
        code, _, errors = self.run_any("account", "devices")
        self.assertEqual(code, 1)
        self.assertIn("当前未登录", errors)
        self.assertEqual(self.run_any("logout")[0], 0)


if __name__ == "__main__":
    unittest.main()
