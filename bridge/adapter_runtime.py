"""Execution-side adapter runtime shared by the member connector and Harness endpoints.

The runtime owns the four safety invariants every execution channel must keep,
regardless of whether the transport is the member long-poll protocol or
``any-harness-bridge/1``:

1. **Idempotent completion** — a task id is executed at most once. A lost
   acknowledgement resubmits the cached result; an interrupted task refuses to
   re-run because side effects cannot be undone.
2. **Serial execution** — one worker runs one task at a time unless a channel
   explicitly declares concurrency.
3. **Lease validation** — malformed, spoofed or misbound tasks are rejected
   before any work happens.
4. **Cancellation correctness** — cancellation is cooperative, and a worker
   whose thread refuses to die turns into a zombie that blocks all future
   tasks rather than running two side-effecting tasks concurrently.

Transports differ in who drives monitoring (the member connector heartbeats
upstream; a bridge endpoint passively serves ``turn/status``), so monitoring
loops stay in the transport layer. This module provides the shared primitives.
"""
from __future__ import annotations

import hashlib
import logging
import os
import queue
import threading
import time
from typing import Any, Callable


INTERRUPTED_RESULT = {
    "ok": False,
    "text": "执行端上次在此任务中断，可能已经产生修改，因此不自动重复执行",
    "session": "",
}


class LeaseError(ValueError):
    """A task failed validation and must be rejected without executing."""


def validate_task_shape(task: Any, *, member: str = "", protocol: int | None = None) -> None:
    """Reject malformed or spoofed tasks before any execution decision."""
    if not isinstance(task, dict) or not all(isinstance(task.get(k), str) and task[k] for k in ("id", "lease", "room", "prompt", "member")):
        raise LeaseError("任务格式无效")
    if member and task.get("member") != member:
        raise LeaseError("任务身份不匹配")
    if protocol is not None and task.get("protocol") != protocol:
        raise LeaseError("成员协议版本不匹配")


def workspace_mismatch(task: dict[str, Any], worker: str, workdir: str) -> bool:
    """A workspace binding is authoritative: different worker or path means the
    grant belongs to another machine or folder and the task must not run."""
    binding = task.get("workspace_binding")
    if not binding:
        return False
    if binding.get("worker") != worker or not binding.get("path"):
        return True
    return os.path.normcase(os.path.realpath(str(binding["path"]))) != os.path.normcase(os.path.realpath(workdir))


class Receipts:
    """Durable per-task receipts making completion idempotent.

    A receipt has two states: ``running`` (written before execution starts) and
    ``finished`` (carrying the result). Any existing receipt — even a stale
    ``running`` one left by a crash — forbids re-execution, because a coding
    task may already have mutated files or external services.
    """

    def __init__(self, directory: str) -> None:
        self.dir = directory
        os.makedirs(directory, exist_ok=True)
        self._lock = threading.RLock()

    def _path(self, task_id: str) -> str:
        return os.path.join(self.dir, hashlib.sha256(task_id.encode()).hexdigest() + ".json")

    def lookup(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            from .common import read_json
            row = read_json(self._path(task_id))
        return row if isinstance(row, dict) else None

    def cached_result(self, task_id: str) -> dict[str, Any] | None:
        """The finished result to resubmit, the interrupted refusal for an
        abandoned receipt, or None when the task was never seen."""
        row = self.lookup(task_id)
        if row is None:
            return None
        result = row.get("result")
        return result if isinstance(result, dict) else dict(INTERRUPTED_RESULT)

    def begin(self, task_id: str) -> bool:
        """Atomically claim execution. False means a receipt already exists and
        the caller must serve the cached outcome instead of running anything."""
        with self._lock:
            if self.lookup(task_id) is not None:
                return False
            from .common import write_json
            write_json(self._path(task_id), {"state": "running", "started": time.time()})
            return True

    def finish(self, task_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            from .common import write_json
            write_json(self._path(task_id), {"state": "finished", "finished": time.time(), "result": result})


class SerialWorker:
    """Run one task at a time in a daemon thread with cooperative cancellation.

    The zombie rule is the safety floor: if a cancelled thread is still alive
    after the join timeout, the worker never starts another task — two
    side-effecting executions must never overlap. ``start`` returns False in
    that case (and while any task is still running), so transports can surface
    a busy/unavailable state instead of silently queueing or duplicating work.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self._zombie = False
        self._cancel_requested = threading.Event()
        self.started_at = 0.0
        self.label = ""

    def busy(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def zombie(self) -> bool:
        with self._lock:
            return self._zombie

    def cancel_requested(self) -> bool:
        return self._cancel_requested.is_set()

    def start(self, label: str, fn: Callable[[], None]) -> bool:
        """Start fn in the worker thread. False when busy or zombied."""
        with self._lock:
            if self._zombie or (self._thread is not None and self._thread.is_alive()):
                return False
            self._cancel_requested.clear()
            self.label = label
            self.started_at = time.monotonic()

            def run() -> None:
                try:
                    fn()
                except Exception as error:
                    # The transport layer reports failures through its own result
                    # channel; the worker thread must never die noisily here.
                    logging.getLogger(__name__).debug("adapter worker task failed: %s", error)

            self._thread = threading.Thread(target=run, daemon=True, name="adapter-runtime-" + label[:24])
            self._thread.start()
            return True

    def cancel(self, cancel_fn: Callable[[], None] | None = None, join_timeout: float = 5.0) -> str:
        """Request cancellation and wait briefly. Returns "stopped" when the
        thread finished, "running" when nothing was active, or "zombie" when
        the thread refused to die — the worker is then permanently blocked."""
        with self._lock:
            thread = self._thread
        if thread is None or not thread.is_alive():
            return "running"
        self._cancel_requested.set()
        if cancel_fn is not None:
            try:
                cancel_fn()
            except Exception as error:
                logging.getLogger(__name__).debug("adapter cancel hook failed: %s", error)
        thread.join(join_timeout)
        if thread.is_alive():
            with self._lock:
                self._zombie = True
            return "zombie"
        return "stopped"

    def wait_done(self, timeout: float) -> bool:
        with self._lock:
            thread = self._thread
        if thread is None:
            return True
        thread.join(timeout)
        return not thread.is_alive()


class SerialQueue:
    """A dispatcher thread executing submitted tasks strictly one at a time.

    Unlike :class:`SerialWorker` — which rejects overlapping work so the
    transport can surface a busy state — this primitive is for endpoints that
    must accept and queue tasks (e.g. a Harness serving ``turn/start``). The
    cancellation-correctness guarantee is structural rather than enforced:
    because every task runs inside the single dispatcher thread, a task that
    never finishes blocks everything behind it forever, so two side-effecting
    executions can never overlap no matter how the tasks behave.

    ``skip_if`` lets the caller cancel queued work cheaply: when a submission
    is popped whose predicate is true, it never runs.
    """

    def __init__(self, name: str = "adapter-queue") -> None:
        self._items: "queue.Queue" = queue.Queue()
        self._lock = threading.RLock()
        self._closed = False
        self._active: str | None = None
        self.active_started = 0.0
        self._thread = threading.Thread(target=self._loop, daemon=True, name=name)
        self._thread.start()

    def submit(self, key: str, fn: Callable[[], None], skip_if: Callable[[], bool] | None = None) -> bool:
        with self._lock:
            if self._closed:
                return False
        self._items.put((key, fn, skip_if))
        return True

    def active(self) -> str | None:
        with self._lock:
            return self._active

    def close(self) -> None:
        with self._lock:
            self._closed = True

    def _loop(self) -> None:
        while True:
            key, fn, skip_if = self._items.get()
            if skip_if is not None and skip_if():
                continue
            with self._lock:
                self._active = key
                self.active_started = time.monotonic()
            try:
                fn()
            except Exception as error:
                logging.getLogger(__name__).debug("adapter queued task failed: %s", error)
            finally:
                with self._lock:
                    self._active = None
