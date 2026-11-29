# -*- coding: utf-8 -*-
"""Reference Harness speaking ``any-harness-bridge/1``.

Run it locally::

    python examples/harness_bridge_stub.py --port 39211

then write a manifest like ``examples/myharness.bridge.json`` into AnY's
harness manifest directory (shown in the discovery UI). AnY will scan the
manifest, ask you to trust it, pair once, and then drive sessions and turns
through this service.

This is the contract reference, not a toy: it embeds AnY's execution-side
adapter runtime (``bridge.adapter_runtime``) so the safety invariants are the
real ones a production Harness must keep —

- ``turn/start`` is idempotent: the same task id never executes twice. A retry
  with the same lease gets the existing turn; a finished task is answered from
  the durable receipt, even after a restart; an interrupted task refuses to
  re-run because its side effects cannot be undone.
- turns execute serially; new ones queue honestly in state ``queued``;
- ``turn/status``/``turn/cancel`` validate the full task id + lease + turn id
  triple, so stale or spoofed operations are rejected;
- cancellation is cooperative, and a worker that cannot stop blocks new work
  instead of overlapping two side-effecting tasks.

The model itself is fake: it echoes prompts after a short delay. Everything
around the model is real.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bridge.adapter_runtime import Receipts, SerialQueue  # noqa: E402

PROTOCOL = "any-harness-bridge/1"
CAPABILITIES = {
    "submit_prompt": True,
    "observe_turn": True,
    "stream_progress": True,
    "cancel_turn": True,
    "resume_session": True,
    "native_session": False,
    "native_session_verify": False,
    "launch_app": False,
    "open_session": False,
    "set_model": False,
    "set_effort": False,
    "file_tools": False,
    "background_when_closed": False,
    "requires_user_open_session": False,
}

class TurnEngine:
    """Serial, receipt-backed turn execution. All mutating operations go
    through one lock; the worker thread never touches the registry directly
    without it."""

    def __init__(self, state_dir: str) -> None:
        self.receipts = Receipts(os.path.join(state_dir, "receipts"))
        # One dispatcher thread runs every turn: serialization and the zombie
        # guarantee are structural — a stuck turn blocks everything behind it,
        # so two side-effecting executions can never overlap.
        self.dispatch = SerialQueue("stub-harness-turns")
        self.lock = threading.RLock()
        self.turns: dict[str, dict] = {}
        self.by_task: dict[str, str] = {}

    # ---------- registry helpers ----------
    def _append_event(self, turn: dict, event_type: str, text: str = "") -> None:
        event = {"type": event_type, "seq": len(turn["events"]) + 1, "ts": time.time()}
        if text:
            event["text"] = text
        turn["events"].append(event)

    def _synthesize_from_receipt(self, task_id: str, lease: str, cached: dict) -> dict:
        """A task whose receipt already exists (finished or interrupted) gets a
        terminal turn view built purely from the receipt — nothing re-executes."""
        turn_id = "turn-" + uuid.uuid4().hex[:16]
        ok = bool(cached.get("ok"))
        text = str(cached.get("text") or "")
        turn = {
            "id": turn_id, "task_id": task_id, "lease": lease, "session": str(cached.get("session") or ""),
            "prompt": "", "mode": "discuss", "state": "completed" if ok else "failed", "ok": ok, "text": text,
            "events": [{"type": "turn/completed" if ok else "turn/failed", "seq": 1, "ts": time.time(), "text": text}],
            "started": time.time(), "finished": time.time(), "from_receipt": True,
        }
        self.turns[turn_id] = turn
        self.by_task[task_id] = turn_id
        return turn

    # ---------- protocol operations ----------
    def start_turn(self, params: dict) -> dict:
        task_id = str(params.get("task_id") or "")
        lease = str(params.get("lease") or "")
        session = str((params.get("session") or {}).get("id") or "")
        if not task_id or not lease or not params.get("prompt") or not params.get("mode"):
            raise ValueError("turn/start missing task_id, lease, prompt or mode")
        with self.lock:
            if session and session not in STATE.sessions:
                raise ValueError("unknown session; call session/open first")
            existing_id = self.by_task.get(task_id)
            if existing_id:
                existing = self.turns[existing_id]
                if existing["lease"] != lease:
                    raise ValueError("task id already claimed by a different lease")
                return {"accepted": True, "turn_id": existing_id, "deduplicated": True}
            cached = self.receipts.cached_result(task_id)
            if cached is not None:
                turn = self._synthesize_from_receipt(task_id, lease, cached)
                return {"accepted": True, "turn_id": turn["id"], "deduplicated": True}
            # The receipt is claimed before the turn exists anywhere else: even
            # a crash between queueing and execution can never re-run this task.
            if not self.receipts.begin(task_id):
                raise ValueError("task id receipt conflict")
            turn = {
                "id": "turn-" + uuid.uuid4().hex[:16], "task_id": task_id, "lease": lease,
                "session": session, "prompt": str(params["prompt"]), "mode": params["mode"],
                "state": "queued", "ok": False, "text": "",
                "events": [{"type": "turn/started", "seq": 1, "ts": time.time()}],
                "started": time.time(),
            }
            self.turns[turn["id"]] = turn
            self.by_task[task_id] = turn["id"]

            def skip() -> bool:
                with self.lock:
                    current = self.turns.get(turn["id"])
                    return current is None or current["state"] != "queued"

            def work() -> None:
                with self.lock:
                    current = self.turns.get(turn["id"])
                    if current is None or current["state"] != "queued":
                        return  # cancelled before it ever started
                    current["state"] = "running"
                self._execute_model(turn["id"])

            self.dispatch.submit(turn["id"], work, skip_if=skip)
        return {"accepted": True, "turn_id": turn["id"]}

    def find_turn(self, params: dict) -> dict:
        with self.lock:
            turn = next((t for t in self.turns.values()
                         if t["id"] == params.get("turn_id")
                         and t["task_id"] == params.get("task_id")
                         and t["lease"] == params.get("lease")), None)
            if turn is None:
                raise ValueError("unknown turn or lease mismatch")
            return turn

    def status(self, params: dict) -> dict:
        with self.lock:
            turn = self.find_turn(params)
            cursor = int(params.get("cursor") or 0)
            events = [dict(e) for e in turn["events"] if e["seq"] > cursor]
            return {
                "task_id": turn["task_id"], "lease": turn["lease"], "turn_id": turn["id"],
                "session": turn["session"], "state": turn["state"], "ok": turn["ok"],
                "text": turn["text"], "events": events,
                "cursor": turn["events"][-1]["seq"] if turn["events"] else 0,
                "elapsed": time.time() - turn["started"],
            }

    def cancel(self, params: dict) -> dict:
        with self.lock:
            turn = self.find_turn(params)
            if turn["state"] == "queued":
                # Never started and never will: the dispatcher skips it.
                self._finish_locked(turn, "cancelled", ok=False, text="")
            elif turn["state"] == "running":
                # Cooperative: the executor notices the state and stops. The
                # receipt still records the cancellation so nothing re-runs.
                self._finish_locked(turn, "cancelled", ok=False, text="")
            return {"cancelled": True, "state": turn["state"]}

    # ---------- execution ----------
    def _finish_locked(self, turn: dict, state: str, ok: bool, text: str) -> None:
        turn["state"] = state
        turn["ok"] = ok
        turn["text"] = text
        turn["finished"] = time.time()
        event_type = {"completed": "turn/completed", "failed": "turn/failed", "cancelled": "turn/cancelled"}[state]
        self._append_event(turn, event_type, text)
        self.receipts.finish(turn["task_id"], {"ok": ok, "text": text, "session": turn["session"], "state": state})

    def _execute_model(self, turn_id: str) -> None:
        """The fake model: progress events, then an echo. Everything around it —
        state transitions, receipts, cancellation — is production-shaped."""
        time.sleep(0.05)
        for step in ("理解任务", "整理回复"):
            time.sleep(0.15)
            with self.lock:
                turn = self.turns.get(turn_id)
                if not turn or turn["state"] != "running":
                    return  # cancelled while working; receipt already written
                self._append_event(turn, "turn/progress", step)
        time.sleep(0.1)
        with self.lock:
            turn = self.turns.get(turn_id)
            if not turn or turn["state"] != "running":
                return
            text = "连接成功" if "连接验证" in turn["prompt"] else "回声：%s" % turn["prompt"][:200]
            self._finish_locked(turn, "completed", ok=True, text=text)
            sess = STATE.sessions.get(turn["session"])
            if sess is not None:
                sess["history"].append({"prompt": turn["prompt"][:200], "text": text})

class State:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.tokens: set[str] = set()
        self.sessions: dict[str, dict] = {}

    def paired(self, token: str) -> bool:
        with self.lock:
            return token in self.tokens

STATE = State()
ENGINE: TurnEngine | None = None

def engine() -> TurnEngine:
    global ENGINE
    if ENGINE is None:
        state_dir = os.environ.get("STUB_HARNESS_STATE") or os.path.join(
            os.path.expanduser("~"), ".stub-harness")
        os.makedirs(state_dir, exist_ok=True)
        ENGINE = TurnEngine(state_dir)
    return ENGINE

def reset_engine(state_dir: str) -> TurnEngine:
    """Tests and repeated local runs get an isolated, explicit state dir."""
    global ENGINE
    ENGINE = TurnEngine(state_dir)
    return ENGINE

def rpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

def rpc_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}

def handle(method: str, params: dict, token: str):
    if method == "bridge/hello":
        return {"protocol": PROTOCOL, "name": "stub-harness", "version": "0.2.0",
                "adapter_api": 1, "capabilities": CAPABILITIES}
    if method == "bridge/capabilities":
        return {"capabilities": CAPABILITIES}
    if method == "bridge/pair":
        their_token = str(params.get("token") or "")
        if len(their_token) < 16:
            raise ValueError("pair token too short")
        with STATE.lock:
            STATE.tokens.add(their_token)
        return {"accepted": True, "harness": {"name": "stub-harness", "version": "0.2.0"}}

    # Everything below requires a paired channel token.
    if not token or not STATE.paired(token):
        raise PermissionError("missing or unknown channel token")

    if method == "session/open":
        with STATE.lock:
            sid = str(params.get("session") or "")
            resumed = bool(sid and sid in STATE.sessions)
            if not resumed:
                sid = "sess-" + uuid.uuid4().hex[:16]
                STATE.sessions[sid] = {"id": sid, "created": time.time(), "history": [],
                                       "room": params.get("room") or {}}
            return {"session": sid, "resumed": resumed}
    if method == "session/close":
        with STATE.lock:
            STATE.sessions.pop(str(params.get("session") or ""), None)
        return {"closed": True}
    if method == "session/status":
        with STATE.lock:
            sid = str(params.get("session") or "")
            return {"session": sid, "open": sid in STATE.sessions}

    if method == "turn/start":
        return engine().start_turn(params)
    if method == "turn/status":
        return engine().status(params)
    if method == "turn/cancel":
        return engine().cancel(params)
    raise ValueError("unknown method: " + method)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the example quiet
        pass

    def _send(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 1024 * 1024:
                return self._send({"error": "too large"}, 413)
            request = json.loads(self.rfile.read(length).decode("utf-8"))
            req_id = request.get("id")
            if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
                return self._send(rpc_error(req_id, -32600, "invalid JSON-RPC request"), 400)
            auth = self.headers.get("Authorization") or ""
            token = auth[7:] if auth.startswith("Bearer ") else ""
            try:
                result = handle(request["method"], request.get("params") or {}, token)
            except PermissionError as error:
                return self._send(rpc_error(req_id, -32001, str(error)), 401)
            except ValueError as error:
                return self._send(rpc_error(req_id, -32602, str(error)), 200)
            return self._send(rpc_result(req_id, result))
        except (ValueError, UnicodeError):
            return self._send(rpc_error(None, -32700, "parse error"), 400)

def main():
    parser = argparse.ArgumentParser(description="Reference any-harness-bridge/1 Harness")
    parser.add_argument("--port", type=int, default=39211)
    parser.add_argument("--state-dir", default="", help="receipt/turn state directory (durable)")
    args = parser.parse_args()
    if args.state_dir:
        reset_engine(args.state_dir)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("stub harness listening on http://127.0.0.1:%d" % args.port)
    print("pairing token entropy comes from AnY; manifest example: examples/myharness.bridge.json")
    server.serve_forever()

if __name__ == "__main__":
    main()
