"""Channel identity matrix: catalog, resolution, compat endpoint view."""
import unittest

import test_contacts_access as support  # noqa: F401  (sets up data dir and registry)
from bridge import channels, execution, registry, room as R


def make(pid, driver, **extra):
    spec = {"id": pid, "driver": driver, "enabled": True}
    spec.update(extra)
    registry.save_agent(spec)


class Channels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make("ch-claude", "claude", bin=["claude"])
        make("ch-codex", "codex", bin=["codex"])
        make("ch-cli", "cli", bin=["gemini"])
        make("ch-acp", "acp", bin=["acp-proto"])
        make("ch-http", "http", endpoint="http://127.0.0.1:9101/hook")
        make("ch-bridge", "bridge", endpoint="http://127.0.0.1:9102/bridge")
        make("ch-external", "external")
        make("ch-user", "external", kind="user")

    def test_catalog_per_driver(self):
        self.assertEqual(channels.catalog("ch-claude"), [channels.CLI, channels.DESKTOP])
        self.assertEqual(channels.catalog("ch-codex"), [channels.CLI, channels.DESKTOP])
        self.assertEqual(channels.catalog("ch-cli"), [channels.CLI])
        self.assertEqual(channels.catalog("ch-acp"), [channels.ACP])
        self.assertEqual(channels.catalog("ch-http"), [channels.HTTP])
        self.assertEqual(channels.catalog("ch-bridge"), [channels.BRIDGE])
        self.assertEqual(channels.catalog("ch-external"), [channels.MEMBER])

    def test_humans_and_unknown_contacts_have_no_execution_channel(self):
        self.assertEqual(channels.catalog("ch-user"), [])
        self.assertEqual(channels.catalog("ch-missing"), [])
        self.assertEqual(channels.static("ch-user"), "")

    def test_static_only_for_single_channel_drivers(self):
        self.assertEqual(channels.static("ch-cli"), channels.CLI)
        self.assertEqual(channels.static("ch-acp"), channels.ACP)
        self.assertEqual(channels.static("ch-http"), channels.HTTP)
        self.assertEqual(channels.static("ch-bridge"), channels.BRIDGE)
        self.assertEqual(channels.static("ch-external"), channels.MEMBER)
        self.assertEqual(channels.static("ch-claude"), "")
        self.assertEqual(channels.static("ch-codex"), "")

    def test_resolve_static_drivers_ignore_stored_endpoint(self):
        # 单通道 driver 没有选择权：即使绑定行里写了别的值也解析到固定通道。
        self.assertEqual(channels.resolve("ch-external", "cli"), channels.MEMBER)
        self.assertEqual(channels.resolve("ch-bridge", "desktop"), channels.BRIDGE)
        self.assertEqual(channels.resolve("ch-acp", ""), channels.ACP)

    def test_resolve_multi_channel_drivers_follow_stored_endpoint(self):
        self.assertEqual(channels.resolve("ch-claude", "desktop"), channels.DESKTOP)
        self.assertEqual(channels.resolve("ch-claude", "cli"), channels.CLI)
        self.assertEqual(channels.resolve("ch-claude", ""), channels.CLI)
        self.assertEqual(channels.resolve("ch-claude", None), channels.CLI)

    def test_compat_endpoint_view(self):
        self.assertEqual(channels.compat_endpoint(channels.ACP), "cli")
        self.assertEqual(channels.compat_endpoint(channels.BRIDGE), "http")
        self.assertEqual(channels.compat_endpoint(channels.CLI), "cli")
        self.assertEqual(channels.compat_endpoint(channels.DESKTOP), "desktop")
        self.assertEqual(channels.compat_endpoint(channels.MEMBER), "member")
        self.assertEqual(channels.compat_endpoint(channels.HTTP), "http")

    def test_remote_channels(self):
        self.assertTrue(channels.remote(channels.DESKTOP))
        self.assertTrue(channels.remote(channels.MEMBER))
        for channel in (channels.CLI, channels.ACP, channels.BRIDGE, channels.HTTP):
            self.assertFalse(channels.remote(channel))

    def test_native_session_shared_only_for_claude_codex(self):
        self.assertTrue(channels.native_shared("ch-claude", channels.CLI))
        self.assertTrue(channels.native_shared("ch-claude", channels.DESKTOP))
        self.assertTrue(channels.native_shared("ch-codex", channels.DESKTOP))
        self.assertFalse(channels.native_shared("ch-cli", channels.CLI))
        self.assertFalse(channels.native_shared("ch-bridge", channels.BRIDGE))

    def test_model_write_blocked_only_on_desktop(self):
        self.assertTrue(channels.model_write_blocked(channels.DESKTOP))
        for channel in (channels.CLI, channels.ACP, channels.BRIDGE, channels.HTTP, channels.MEMBER):
            self.assertFalse(channels.model_write_blocked(channel))


class BindingComposition(unittest.TestCase):
    """execution.binding 的组合视图：channel 是主身份，endpoint 是派生兼容视图。"""

    @classmethod
    def setUpClass(cls):
        Channels.setUpClass()  # 联系人 fixtures 与类执行顺序无关（unittest 按字母序跑类）

    def setUp(self):
        self.rooms = []

    def tearDown(self):
        for room in self.rooms:
            R.rooms.unload(room.id)

    def room(self, *participants):
        r = R.rooms.create("通道绑定", "", support.DATA, participants=list(participants))
        self.rooms.append(r)
        return r

    def test_binding_composes_channel_and_compat_endpoint(self):
        r = self.room("ch-bridge", "ch-acp", "ch-external")
        cases = {"ch-bridge": (channels.BRIDGE, "http"), "ch-acp": (channels.ACP, "cli"), "ch-external": (channels.MEMBER, "member")}
        for pid, (channel, endpoint) in cases.items():
            bound = execution.binding(r, pid)
            self.assertEqual(bound["channel"], channel, pid)
            self.assertEqual(bound["endpoint"], endpoint, pid)
            self.assertEqual(bound["phase"], "ready", pid)

    def test_binding_carries_native_session_from_meta(self):
        r = self.room("ch-claude")
        r.meta["ch-claude_session"] = "sid-compose"
        bound = execution.binding(r, "ch-claude")
        self.assertEqual(bound["native_session"], "sid-compose")
        self.assertEqual(bound["channel"], channels.CLI)

    def test_describe_labels_are_channel_honest(self):
        r = self.room("ch-bridge", "ch-acp", "ch-cli")
        self.assertEqual(execution.describe(r, "ch-bridge")["label"], "Harness 桥接")
        self.assertEqual(execution.describe(r, "ch-acp")["label"], "ACP 应用服务")
        self.assertEqual(execution.describe(r, "ch-cli")["label"], "CLI 直连")
        described = execution.describe(r, "ch-bridge")
        self.assertEqual(described["channel"], channels.BRIDGE)
        self.assertEqual(described["endpoint"], "http")


if __name__ == "__main__":
    unittest.main()
