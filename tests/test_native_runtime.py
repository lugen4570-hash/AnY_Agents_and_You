"""Exercise the native client's shared local protocol against a real core."""
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bridge.cli import CliError, LocalClient, room_path


CORE = """
import os, time
from pathlib import Path
from bridge import web
from bridge import room as rooms

web.start_lan_listener = lambda: (None, None)
web.start_tailscale_listener = lambda *args, **kwargs: (None, None)

def reply(ai, prompt, sid, images, mode=None, room=None):
    room.push_live(ai, {"answer_item": "answer", "answer_delta": "first part"})
    deadline = time.monotonic() + 15
    while not Path(os.environ["NATIVE_TEST_GATE"]).exists() and time.monotonic() < deadline:
        time.sleep(.05)
    return True, "final native reply", "local-test-session", []

rooms.ai_caller = reply
web.main(headless=True)
"""


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def until(check, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if value := check():
            return value
        time.sleep(.08)
    raise AssertionError("timed out waiting for local AnY")


class NativeRuntime(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.gate = self.data / "finish"
        self.port = free_port()
        self.env = dict(
            os.environ, ROUNDTABLE_LOG_DIR=str(self.data), ROUNDTABLE_DEFAULT_DIR=str(self.data),
            ROUNDTABLE_NO_BROWSER="1", ROUNDTABLE_OWNER_LIFECYCLE="1", ROUNDTABLE_NATIVE_LAUNCH="1",
            ROUNDTABLE_STARTUP_LEASE="12", ROUNDTABLE_DETACHED_CLI="0", NATIVE_TEST_GATE=str(self.gate),
            PYTHONIOENCODING="utf-8",
        )
        old = self.data / "meetings" / "legacy-room"
        old.mkdir(parents=True)
        (old / "meeting.json").write_text(
            json.dumps({"title": "历史会话", "workdir": str(self.data), "status": "open"}),
            encoding="utf-8",
        )
        (old / "log.jsonl").write_text(
            json.dumps({"speaker": "你", "text": "旧记录", "time": "10:00", "id": 90}) + "\n",
            encoding="utf-8",
        )
        contacts = self.data / "agents.d"
        contacts.mkdir()
        (contacts / "old-contact.json").write_text(
            json.dumps({"id": "old-contact", "driver": "external", "label": "旧联系人", "enabled": True}),
            encoding="utf-8",
        )

    def start(self, port):
        child = subprocess.Popen([sys.executable, "-c", CORE], cwd=ROOT,
                                 env=dict(self.env, ROUNDTABLE_PORT=str(port)),
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.stop, child)
        return child

    @staticmethod
    def stop(child):
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)

    def browser(self, method="GET", path="/", body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=1)
        try:
            conn.request(method, path, body, headers or {})
            response = conn.getresponse()
            return response.status, response.getheader("Set-Cookie"), response.read()
        finally:
            conn.close()

    def wait_ready(self):
        def ready():
            try:
                return self.browser("GET", "/api/server/info")[0] == 200
            except OSError:
                return False
        until(ready)

    @staticmethod
    def lease(client, tab, action):
        client.call("/api/ui/session", {"tab": tab * 24, "instance": tab * 24, "action": action})

    def test_concurrent_clients_drain_busy_and_reopen_legacy_data(self):
        child = self.start(self.port)
        self.wait_ready()
        native = LocalClient(self.port)
        browser = LocalClient(self.port)
        code, cookie, content = self.browser("HEAD")
        self.assertEqual((code, content), (200, b""))
        self.assertTrue(cookie.startswith("rt_owner="))
        self.assertEqual(self.browser()[0], 200)
        self.lease(native, "n", "open")
        self.lease(browser, "w", "open")
        self.assertTrue(any(row["id"] == "legacy-room" for row in native.call("/api/rooms")["rooms"]))
        self.assertEqual(native.call("/api/r/legacy-room/messages?since=0&live=1")["messages"][0]["text"], "旧记录")
        self.assertIn("old-contact", [row["id"] for row in native.call("/api/agents?summary=1")["agents"]])

        room_id = native.call("/api/rooms/new", {"title": "共享会话", "participants": ["codex"],
                                                "permissions": {"codex": {"work": True, "files": False}}})["id"]
        path = room_path(room_id, "").rstrip("/")
        native.call(path + "/open", {})
        former_permissions = native.call(path + "/state")["permissions"]["codex"]
        self.assertTrue(native.call(path + "/participants/compare", {
            "expected": ["codex"], "participants": ["codex", "old-contact"],
        })["ok"])
        self.assertEqual(native.call(path + "/state")["permissions"]["codex"], former_permissions)
        with self.assertRaises(CliError) as conflict:
            browser.call(path + "/participants/compare", {"expected": ["codex"], "participants": []})
        self.assertEqual(conflict.exception.status, 409)
        headers = {"X-RT-Token": cookie.split(";", 1)[0].split("=", 1)[1]}
        code, _, content = self.browser("POST", path + "/upload?name=example.txt", b"attachment fixture", headers)
        self.assertEqual(code, 200)
        attachment = json.loads(content)
        native.call(path + "/send", {"text": "@codex preview", "attachments": [attachment]})
        code, _, content = self.browser("GET", attachment["url"], headers=headers)
        self.assertEqual((code, content), (200, b"attachment fixture"))
        until(lambda: native.call(path + "/messages?live=1").get("live", {}).get("codex", {}).get("answer") == "first part")
        cli = subprocess.run([sys.executable, "-m", "bridge.cli", "--port", str(self.port), "messages", room_id],
                             cwd=ROOT, env=self.env, capture_output=True, encoding="utf-8", timeout=10, check=True)
        self.assertIn("@codex preview", [m["text"] for m in json.loads(cli.stdout)["messages"]])
        self.assertNotIn("live", json.loads(cli.stdout))
        self.lease(native, "n", "close")
        self.lease(browser, "w", "close")
        with self.assertRaises(subprocess.TimeoutExpired):
            child.wait(timeout=2.4)
        self.gate.touch()
        self.assertEqual(child.wait(timeout=15), 0)

        restarted = self.start(self.port)
        self.wait_ready()
        native = LocalClient(self.port)
        self.lease(native, "n", "open")
        batch = native.call(path + "/messages?live=1")
        self.assertIn("final native reply", [m["text"] for m in batch["messages"]])
        self.assertEqual(batch["live"], {})
        self.lease(native, "n", "close")
        self.assertEqual(restarted.wait(timeout=15), 0)

    def test_exclusive_data_lock_recovers_after_core_crash(self):
        first = self.start(self.port)
        self.wait_ready()
        refused = self.start(free_port())
        self.assertEqual(refused.wait(timeout=15), 1)
        self.stop(first)
        retry = self.start(self.port)
        self.wait_ready()
        native = LocalClient(self.port)
        self.lease(native, "n", "open")
        self.assertEqual(native.call("/api/r/legacy-room/messages")["next"], 1)
        self.lease(native, "n", "close")
        self.assertEqual(retry.wait(timeout=15), 0)


if __name__ == "__main__":
    unittest.main()
