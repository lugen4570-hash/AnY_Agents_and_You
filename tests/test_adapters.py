# -*- coding: utf-8 -*-
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
_BOOT_TMP = tempfile.mkdtemp(prefix="rt_adapters_")
os.environ["ROUNDTABLE_LOG_DIR"] = _BOOT_TMP

from bridge import adapters, common, discovery, registry


def inspect(entry, specs=None, conn_cat=None, host_map=None):
    return discovery._inspect_entry(entry, set(), specs or {}, conn_cat or {}, host_map or {}, set())


class CandidateMatrix(unittest.TestCase):
    """钉死「检测事实 → 候选适配器列表」的语义矩阵。"""

    def test_claude_cli_product_offers_claude_cli_candidate_first(self):
        entry = {"id": "claude", "cli": {"driver": "claude", "bin": ["claude"]},
                 "mcp": {"id": "claude"}}
        with patch.object(discovery, "_find_cli", return_value="claude.exe"):
            item = inspect(entry, host_map={"claude": {"installed": False}})
        cands = item["candidates"]
        self.assertEqual(cands[0]["adapter"], adapters.CLAUDE_CLI)
        self.assertEqual(cands[0]["automation"], adapters.FULL)
        self.assertTrue(cands[0]["capabilities"]["native_session_verify"])
        self.assertTrue(cands[0]["capabilities"]["file_tools"])
        self.assertEqual(item["level"], "direct")
        self.assertEqual(item["via"], "claude")

    def test_acp_outranks_generic_cli(self):
        entry = {"id": "someagent", "cli": {"bin": ["someagent"]}, "acp": {"bin": ["someagent"]}}
        with patch.object(discovery, "_find_cli", return_value="agent.exe"):
            item = inspect(entry)
        adapters_order = [c["adapter"] for c in item["candidates"]]
        self.assertEqual(adapters_order, [adapters.GENERIC_ACP, adapters.GENERIC_CLI])
        self.assertEqual(item["options"], ["acp", "cli"])
        self.assertEqual(item["via"], "acp")

    def test_mcp_standby_is_fallback_when_full_automation_exists(self):
        entry = {"id": "bothy", "cli": {"bin": ["bothy"]}, "desktop": {"detect": ["x"]},
                 "mcp": {"id": "bothy-host"}}
        with patch.object(discovery, "_find_cli", return_value="bothy.exe"), \
             patch.object(discovery, "_find_desktop", return_value="desk.exe"):
            item = inspect(entry, host_map={"bothy-host": {"installed": False}})
        by_adapter = {c["adapter"]: c for c in item["candidates"]}
        self.assertEqual(by_adapter[adapters.MCP_STANDBY]["state"], adapters.FALLBACK)
        self.assertEqual(by_adapter[adapters.GENERIC_CLI]["state"], adapters.INSTALLABLE)

    def test_mcp_standby_installable_when_it_is_the_only_path(self):
        entry = {"id": "deskonly", "desktop": {"detect": ["x"]}, "mcp": {"id": "desk-host"}}
        with patch.object(discovery, "_find_cli", return_value=None), \
             patch.object(discovery, "_find_desktop", return_value="desk.exe"):
            item = inspect(entry, host_map={"desk-host": {"installed": False}})
        self.assertEqual(len(item["candidates"]), 1)
        self.assertEqual(item["candidates"][0]["state"], adapters.INSTALLABLE)
        self.assertEqual(item["candidates"][0]["automation"], adapters.ASSISTED)
        self.assertTrue(item["candidates"][0]["capabilities"]["requires_user_open_session"])
        self.assertFalse(item["candidates"][0]["capabilities"]["background_when_closed"])
        self.assertEqual(item["level"], "mcp")

    def test_mcp_standby_ready_only_with_live_heartbeat(self):
        entry = {"id": "stb", "desktop": {"detect": ["x"]}, "mcp": {"id": "stb-host"}}
        spec = {"stb": {"enabled": True, "driver": "external"}}
        with patch.object(discovery, "_find_cli", return_value=None), \
             patch.object(discovery, "_find_desktop", return_value="desk.exe"):
            item = inspect(entry, specs=spec, host_map={"stb-host": {"installed": True}})
        # 没有心跳：configured，不是 ready——配置存在不能冒充连接成功
        self.assertEqual(item["candidates"][0]["state"], adapters.CONFIGURED)
        self.assertFalse(item["connected"])

        from bridge import members
        with patch.object(discovery, "_find_cli", return_value=None),              patch.object(discovery, "_find_desktop", return_value="desk.exe"),              patch.object(members.broker, "status", return_value={"automatic": True, "standby": True, "roundtrip": True}):
            item2 = inspect(entry, specs=spec, host_map={"stb-host": {"installed": True}})
        self.assertEqual(item2["candidates"][0]["state"], adapters.READY)
        self.assertEqual(item2["candidates"][0]["evidence"]["roundtrip"], True)
        self.assertTrue(item2["connected"])

    def test_connector_heartbeat_does_not_mark_standby_candidate_ready(self):
        """成员连接端（connector）的心跳不能借给 mcp-standby 候选当就绪证据。"""
        entry = {"id": "stb", "desktop": {"detect": ["x"]}, "mcp": {"id": "stb-host"}}
        spec = {"stb": {"enabled": True, "driver": "external"}}
        from bridge import members
        with patch.object(discovery, "_find_cli", return_value=None),              patch.object(discovery, "_find_desktop", return_value="desk.exe"),              patch.object(members.broker, "status", return_value={"automatic": True, "standby": False}):
            item = inspect(entry, specs=spec, host_map={"stb-host": {"installed": True}})
        self.assertNotEqual(item["candidates"][0]["state"], adapters.READY)
        # 但联系人层面确实连着（经连接端），这是两回事
        self.assertTrue(item["connected"])
    def test_cli_candidate_states_follow_verification_evidence(self):
        entry = {"id": "statetest", "cli": {"bin": ["statetest"]}}
        with patch.object(discovery, "_find_cli", return_value="st.exe"):
            plain = inspect(entry)
            self.assertEqual(plain["candidates"][0]["state"], adapters.INSTALLABLE)

            spec = {"statetest": {"enabled": True, "driver": "cli"}}
            unchecked = inspect(entry, specs=spec, conn_cat={"statetest": {"state": "unchecked"}})
            self.assertEqual(unchecked["candidates"][0]["state"], adapters.CONFIGURED)

            failed = inspect(entry, specs=spec, conn_cat={"statetest": {"state": "failed"}})
            self.assertEqual(failed["candidates"][0]["state"], adapters.FAILED)

            ready = inspect(entry, specs=spec, conn_cat={"statetest": {"state": "ready"}})
            self.assertEqual(ready["candidates"][0]["state"], adapters.READY)

    def test_configured_driver_mismatch_does_not_claim_state(self):
        """配置成 cli 的产品，acp 候选不能跟着算 configured。"""
        entry = {"id": "mixup", "cli": {"bin": ["mixup"]}, "acp": {"bin": ["mixup"]}}
        spec = {"mixup": {"enabled": True, "driver": "cli"}}
        with patch.object(discovery, "_find_cli", return_value="mx.exe"):
            item = inspect(entry, specs=spec, conn_cat={"mixup": {"state": "ready"}})
        by_adapter = {c["adapter"]: c for c in item["candidates"]}
        self.assertEqual(by_adapter[adapters.GENERIC_ACP]["state"], adapters.INSTALLABLE)
        self.assertEqual(by_adapter[adapters.GENERIC_CLI]["state"], adapters.READY)

    def test_generic_cli_capabilities_follow_args_template(self):
        caps = adapters.cli_capabilities(
            {"new": ["-p", "{prompt}"], "resume": ["--resume", "{session}"], "model": ["--model", "{model}"]},
            {"type": "json", "session": "session_id"})
        self.assertTrue(caps["resume_session"])
        self.assertTrue(caps["native_session_verify"])
        self.assertTrue(caps["set_model"])
        self.assertFalse(caps["set_effort"])
        bare = adapters.cli_capabilities({"new": ["-p", "{prompt}"]}, {"type": "text"})
        self.assertFalse(bare["resume_session"])
        self.assertFalse(bare["native_session_verify"])

    def test_desktop_without_automation_path_is_unsupported(self):
        entry = {"id": "closed", "desktop": {"detect": ["x"]}}
        with patch.object(discovery, "_find_cli", return_value=None), \
             patch.object(discovery, "_find_desktop", return_value="desk.exe"):
            item = inspect(entry)
        self.assertEqual(item["candidates"], [])
        self.assertEqual(item["level"], "unsupported")
        self.assertEqual(item["automation"], adapters.UNSUPPORTED)

    def test_discovery_only_products_offer_no_candidates(self):
        entry = {"id": "devin", "cli": {"bin": ["devin"]}, "discovery_only": True}
        with patch.object(discovery, "_find_cli", return_value="devin.exe"):
            item = inspect(entry)
        self.assertEqual(item["candidates"], [])
        self.assertEqual(item["level"], "unsupported")
        self.assertEqual(item["options"], [])


class CompatView(unittest.TestCase):
    def test_empty_candidates_distinguish_present_from_absent(self):
        self.assertEqual(adapters.compat_view([], present=True), ("unsupported", "none", []))
        self.assertEqual(adapters.compat_view([], present=False, default_level="direct"), ("direct", "none", []))
        self.assertEqual(adapters.compat_view([], present=False, default_level="mcp"), ("mcp", "none", []))

    def test_score_ordering_matches_priority_ladder(self):
        cands = adapters.finalize([
            adapters.candidate(adapters.MCP_STANDBY, adapters.INSTALLABLE),
            adapters.candidate(adapters.GENERIC_CLI, adapters.INSTALLABLE),
            adapters.candidate(adapters.GENERIC_ACP, adapters.INSTALLABLE),
        ])
        self.assertEqual([c["adapter"] for c in cands],
                         [adapters.GENERIC_ACP, adapters.GENERIC_CLI, adapters.MCP_STANDBY])
        level, via, options = adapters.compat_view(cands)
        self.assertEqual(level, "direct")
        self.assertEqual(via, "acp")
        self.assertEqual(options, ["acp", "cli", "mcp"])

    def test_ready_fallback_rule_only_applies_to_installable(self):
        """already-ready mcp 不因为 cli 在场被降成 fallback——它真在用。"""
        cands = adapters.finalize([
            adapters.candidate(adapters.GENERIC_CLI, adapters.READY),
            adapters.candidate(adapters.MCP_STANDBY, adapters.READY),
        ])
        by_adapter = {c["adapter"]: c for c in cands}
        self.assertEqual(by_adapter[adapters.MCP_STANDBY]["state"], adapters.READY)


class BridgeCandidates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.old_log = common.LOG_DIR
        common.LOG_DIR = discovery.LOG_DIR = registry.LOG_DIR = self.tmp.name
        os.makedirs(os.path.join(self.tmp.name, "agents.d"), exist_ok=True)
        discovery._state.update(scanning=False, last_scan=0.0, items=[])

    def tearDown(self):
        common.LOG_DIR = discovery.LOG_DIR = registry.LOG_DIR = self.old_log
        discovery._state.update(scanning=False, last_scan=0.0, items=[])
        self.tmp.cleanup()

    def _write_manifest(self, caps):
        import json
        harness_dir = os.path.join(self.tmp.name, "harnesses")
        os.makedirs(harness_dir, exist_ok=True)
        path = os.path.join(harness_dir, "myharness.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({
                "protocol": "any-harness-bridge/1",
                "name": "My Harness",
                "version": "0.1.0",
                "transport": {"type": "local-http", "url": "http://127.0.0.1:39999"},
                "auth": {"type": "pairing-token"},
                "capabilities": caps,
            }, handle)
        return path

    def test_bridge_candidate_mirrors_manifest_capabilities(self):
        caps = {"submit_prompt": True, "observe_turn": True, "cancel_turn": True,
                "stream_progress": True, "resume_session": False, "native_session": False}
        path = self._write_manifest(caps)
        from bridge import harness_bridge
        with patch.object(harness_bridge, "manifest_dirs", return_value=[os.path.dirname(path)]):
            items = discovery._scan_bridge_items({}, {}, set())
        self.assertEqual(len(items), 1)
        cand = items[0]["candidates"][0]
        self.assertEqual(cand["adapter"], adapters.ANY_BRIDGE_V1)
        self.assertTrue(cand["capabilities"]["cancel_turn"])
        self.assertTrue(cand["capabilities"]["stream_progress"])
        self.assertFalse(cand["capabilities"]["resume_session"])
        self.assertEqual(cand["state"], adapters.INSTALLABLE)
        self.assertEqual(cand["automation"], adapters.FULL)
        self.assertEqual(items[0]["installation"]["version"], "0.1.0")

    def test_bridge_candidate_unsupported_without_required_caps(self):
        path = self._write_manifest({"submit_prompt": False, "observe_turn": True})
        from bridge import harness_bridge
        with patch.object(harness_bridge, "manifest_dirs", return_value=[os.path.dirname(path)]):
            items = discovery._scan_bridge_items({}, {}, set())
        cand = items[0]["candidates"][0]
        self.assertEqual(cand["state"], adapters.STATE_UNSUPPORTED)
        self.assertEqual(cand["automation"], adapters.UNSUPPORTED)
        self.assertIn("submit_prompt", cand["reason"])


if __name__ == "__main__":
    unittest.main()
