import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bridge import app_settings, common, data_export


class AppSettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_log_dir = common.LOG_DIR
        self.old_meet_dir = common.MEET_DIR
        self.old_trash_dir = common.TRASH_DIR
        common.LOG_DIR = self.tmp.name
        common.MEET_DIR = os.path.join(self.tmp.name, "meetings")
        common.TRASH_DIR = os.path.join(self.tmp.name, "trash")

    def tearDown(self):
        common.LOG_DIR = self.old_log_dir
        common.MEET_DIR = self.old_meet_dir
        common.TRASH_DIR = self.old_trash_dir
        self.tmp.cleanup()

    def test_defaults_and_validated_roundtrip(self):
        self.assertEqual(app_settings.load(), app_settings.DEFAULTS)
        workspace = os.path.join(self.tmp.name, "workspace")
        os.mkdir(workspace)
        saved = app_settings.save({
            "global_instructions": "回复保持简洁。\n提交前运行测试。",
            "response_language": "zh-CN",
            "default_room_mode": "work",
            "default_workdir": workspace,
            "approval_timeout_seconds": 120,
        })
        self.assertEqual(saved["default_room_mode"], "work")
        self.assertEqual(saved["approval_timeout_seconds"], 120)
        self.assertEqual(app_settings.load()["default_workdir"], os.path.normpath(workspace))

    def test_rejects_unknown_fields_invalid_ranges_and_missing_workdir(self):
        with self.assertRaises(app_settings.AppSettingsError):
            app_settings.save({"theme": "dark"})
        with self.assertRaises(app_settings.AppSettingsError):
            app_settings.save({"approval_timeout_seconds": 5})
        with self.assertRaises(app_settings.AppSettingsError):
            app_settings.save({"default_workdir": os.path.join(self.tmp.name, "missing")})
        self.assertEqual(app_settings.load(), app_settings.DEFAULTS)

    def test_prompt_suffix_combines_language_and_global_instructions(self):
        app_settings.save({"response_language": "zh-CN", "global_instructions": "先给结论。"})
        prompt = app_settings.prompt_suffix()
        self.assertIn("优先使用简体中文", prompt)
        self.assertIn("全局偏好", prompt)
        self.assertIn("先给结论。", prompt)
        self.assertNotEqual(prompt, app_settings.load()["global_instructions"])



    def test_collaboration_execution_defaults_and_reset(self):
        saved = app_settings.save({
            "file_guard_auto_idle_minutes": 45,
            "file_claim_default_minutes": 60,
            "file_claim_max_minutes": 180,
            "non_git_work_policy": "block",
            "invite_expiry_days": 3,
            "invite_default_post": False,
            "invite_default_trigger": True,
            "trash_retention_days": 14,
        })
        self.assertEqual(saved["file_guard_auto_idle_minutes"], 45)
        self.assertEqual(saved["non_git_work_policy"], "block")
        defaults = app_settings.invite_defaults()
        self.assertEqual(defaults["expires_days"], 3)
        self.assertEqual(defaults["permissions"], {"read": True, "post": False, "trigger": True})
        with self.assertRaises(app_settings.AppSettingsError):
            app_settings.save({"file_claim_default_minutes": 240})
        self.assertEqual(app_settings.reset(), app_settings.DEFAULTS)
        self.assertEqual(app_settings.load(), app_settings.DEFAULTS)

    def test_export_contains_meetings_and_config_but_not_credentials(self):
        os.makedirs(os.path.join(common.MEET_DIR, "room-a", "files"), exist_ok=True)
        os.makedirs(common.TRASH_DIR, exist_ok=True)
        for root in (common.MEET_DIR, common.TRASH_DIR):
            jobs = os.path.join(root, "room-a", "jobs")
            os.makedirs(jobs, exist_ok=True)
            for status in ("running", "done", "cancelled", "collected"):
                with open(os.path.join(jobs, status + ".json"), "w", encoding="utf-8") as handle:
                    json.dump({"status": status, "bridge_key": "private-marker"}, handle)
        with open(os.path.join(common.MEET_DIR, "room-a", "meeting.json"), "w", encoding="utf-8") as handle:
            handle.write('{"title":"导出测试"}')
        with open(os.path.join(common.MEET_DIR, "room-a", "files", "note.txt"), "w", encoding="utf-8") as handle:
            handle.write("hello")
        app_settings.save({"invite_expiry_days": 5})
        with open(os.path.join(common.LOG_DIR, "agents.json"), "w", encoding="utf-8") as handle:
            json.dump({"agents": [{"id": "svc", "endpoint": "https://example.test", "token": "secret-token", "headers": {"Authorization": "Bearer secret-token"}}]}, handle)
        for secret in ("contact_keys.json", "devices.json", "invites.json", "cloud-account.json"):
            with open(os.path.join(common.LOG_DIR, secret), "w", encoding="utf-8") as handle:
                handle.write("{}")
        target = os.path.join(self.tmp.name, "export.zip")
        manifest = data_export.build(target)
        self.assertGreaterEqual(manifest["files"], 3)
        with zipfile.ZipFile(target) as zf:
            names = set(zf.namelist())
            self.assertFalse(any("/jobs/" in name for name in names))
            self.assertFalse(any(b"private-marker" in zf.read(name) for name in names))
            self.assertIn("meetings/room-a/meeting.json", names)
            self.assertIn("meetings/room-a/files/note.txt", names)
            self.assertIn("config/app_settings.json", names)
            self.assertIn("config/agents.json", names)
            agents_export = zf.read("config/agents.json").decode("utf-8")
            self.assertNotIn("secret-token", agents_export)
            self.assertIn("<redacted>", agents_export)
            self.assertIn("manifest.json", names)
            self.assertNotIn("config/contact_keys.json", names)
            self.assertFalse(any(name.endswith("invites.json") for name in names))
            exported_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        self.assertIn("contact_keys.json", exported_manifest["excluded_secret_files"])


if __name__ == "__main__":
    unittest.main()
