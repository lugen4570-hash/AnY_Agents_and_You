# -*- coding: utf-8 -*-
"""Pin the execution-side runtime invariants: idempotent completion, serial
execution, lease validation and cancellation correctness."""
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("ROUNDTABLE_LOG_DIR", tempfile.mkdtemp(prefix="rt_art_"))

from bridge.adapter_runtime import (INTERRUPTED_RESULT, LeaseError, Receipts,  # noqa: E402
                                    SerialQueue, SerialWorker, validate_task_shape, workspace_mismatch)


def task(**overrides):
    row = {"id": "t1", "lease": "l1", "room": "r1", "prompt": "p", "member": "m1", "protocol": 1}
    row.update(overrides)
    return row


class TestValidation(unittest.TestCase):
    def test_shape_member_and_protocol(self):
        validate_task_shape(task(), member="m1", protocol=1)
        for bad, why in [
            (task(id=""), "missing id"),
            (task(lease=""), "missing lease"),
            (task(member="other"), "spoofed member"),
            (task(protocol=2), "wrong protocol"),
            ("not-a-dict", "not a dict"),
        ]:
            with self.subTest(why=why), self.assertRaises(LeaseError):
                validate_task_shape(bad, member="m1", protocol=1)

    def test_serial_queue_order_and_no_overlap(self):
        ran, active = [], []
        gate = threading.Event()

        def make(name):
            def work():
                active.append(name)
                gate.wait(5)
                gate.clear()
                active.remove(name)
                ran.append(name)
            return work

        q = SerialQueue("test")
        q.submit("a", make("a"))
        q.submit("b", make("b"))
        gate.set()  # let a finish
        deadline = time.time() + 5
        while len(ran) < 2 and time.time() < deadline:
            gate.set()
            time.sleep(0.02)
        self.assertEqual(ran, ["a", "b"])  # FIFO order
        self.assertEqual(active, [])

    def test_serial_queue_skip_if_cancels_queued_work(self):
        ran = []
        q = SerialQueue("test-skip")
        blocker = threading.Event()
        q.submit("a", lambda: blocker.wait(5))
        time.sleep(0.1)  # a is inside the dispatcher now
        q.submit("b", lambda: ran.append("b"), skip_if=lambda: True)
        q.submit("c", lambda: ran.append("c"))
        blocker.set()
        deadline = time.time() + 5
        while "c" not in ran and time.time() < deadline:
            time.sleep(0.02)
        self.assertEqual(ran, ["c"])  # b was skipped before it ever started

    def test_workspace_binding(self):
        wd = tempfile.mkdtemp(prefix="rt_art_wd_")
        bound = task(workspace_binding={"worker": "w1", "path": wd})
        self.assertFalse(workspace_mismatch(bound, "w1", wd))
        self.assertTrue(workspace_mismatch(bound, "other-worker", wd))
        self.assertTrue(workspace_mismatch(bound, "w1", tempfile.mkdtemp(prefix="rt_art_other_")))
        self.assertTrue(workspace_mismatch(task(workspace_binding={"worker": "w1", "path": ""}), "w1", wd))
        self.assertFalse(workspace_mismatch(task(), "w1", wd))


class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_begin_once_and_cached_result(self):
        receipts = Receipts(self.tmp.name)
        self.assertTrue(receipts.begin("t1"))
        self.assertFalse(receipts.begin("t1"), "second begin must not re-claim")
        receipts.finish("t1", {"ok": True, "text": "done", "session": "s"})
        self.assertEqual(receipts.cached_result("t1"), {"ok": True, "text": "done", "session": "s"})

    def test_interrupted_never_reexecutes(self):
        receipts = Receipts(self.tmp.name)
        receipts.begin("t2")  # crash before finish -> stale running receipt
        cached = receipts.cached_result("t2")
        self.assertEqual(cached, INTERRUPTED_RESULT)
        self.assertFalse(cached["ok"])
        self.assertFalse(receipts.begin("t2"))

    def test_unknown_task_has_no_cache(self):
        receipts = Receipts(self.tmp.name)
        self.assertIsNone(receipts.cached_result("never-seen"))

    def test_receipts_survive_restart(self):
        receipts = Receipts(self.tmp.name)
        receipts.begin("t3")
        receipts.finish("t3", {"ok": True, "text": "persisted", "session": ""})
        reopened = Receipts(self.tmp.name)
        self.assertEqual(reopened.cached_result("t3")["text"], "persisted")
        self.assertFalse(reopened.begin("t3"))


class TestSerialWorker(unittest.TestCase):
    def test_serial_execution_and_busy(self):
        worker = SerialWorker()
        order = []
        first_entered = threading.Event()
        release = threading.Event()

        def first():
            order.append("first-enter")
            first_entered.set()
            release.wait(5)
            order.append("first-done")

        self.assertTrue(worker.start("first", first))
        self.assertTrue(first_entered.wait(5))
        self.assertTrue(worker.busy())
        self.assertFalse(worker.start("second", lambda: order.append("second")), "must not run two tasks at once")
        release.set()
        self.assertTrue(worker.wait_done(5))
        self.assertFalse(worker.busy())
        self.assertTrue(worker.start("second", lambda: order.append("second")))
        self.assertTrue(worker.wait_done(5))
        self.assertEqual(order, ["first-enter", "first-done", "second"])

    def test_cancel_stops_cooperative_thread(self):
        worker = SerialWorker()
        cancelled = threading.Event()

        def work():
            while not worker.cancel_requested():
                time.sleep(0.01)
            cancelled.set()

        self.assertTrue(worker.start("coop", work))
        self.assertEqual(worker.cancel(join_timeout=5), "stopped")
        self.assertTrue(cancelled.is_set())
        self.assertFalse(worker.zombie())
        self.assertTrue(worker.start("next", lambda: None), "worker recovers after clean stop")

    def test_zombie_blocks_future_tasks(self):
        worker = SerialWorker()
        forever = threading.Event()

        def work():
            forever.wait(30)  # ignores cancellation entirely

        self.assertTrue(worker.start("stuck", work))
        cancel_calls = []
        self.assertEqual(worker.cancel(cancel_fn=lambda: cancel_calls.append(1), join_timeout=0.2), "zombie")
        self.assertTrue(cancel_calls, "cancel hook must run")
        self.assertTrue(worker.zombie())
        self.assertFalse(worker.start("another", lambda: None), "zombie must block all future tasks")
        forever.set()  # let the daemon thread exit so the test process is clean

    def test_cancel_without_active_task(self):
        worker = SerialWorker()
        self.assertEqual(worker.cancel(), "running")


if __name__ == "__main__":
    unittest.main()
