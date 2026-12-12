import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bridge import app_settings, common


class AppSettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_log_dir = common.LOG_DIR
        common.LOG_DIR = self.tmp.name

    def tearDown(self):
        common.LOG_DIR = self.old_log_dir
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


if __name__ == "__main__":
    unittest.main()
