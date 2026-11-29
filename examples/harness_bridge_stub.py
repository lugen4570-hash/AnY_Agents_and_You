# -*- coding: utf-8 -*-
"""Reference fake Harness speaking ``any-harness-bridge/1``.

Run it locally::

    python examples/harness_bridge_stub.py --port 39211

then write a manifest like ``examples/myharness.bridge.json`` into AnY's
harness manifest directory (shown in the discovery UI). AnY will scan the
manifest, ask you to trust it, pair once, and then drive sessions and turns
through this service.

The stub is deliberately simple: it keeps sessions/turns in memory, echoes
prompts back after a short delay, emits progress events, supports cancellation
and resumes sessions by id. It is a contract reference, not a real model.
"""
from __future__ import annotations

import argparse
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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


class State:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.tokens: set[str] = set()
        self.sessions: dict[str, dict] = {}
        self.turns: dict[str, dict] = {}

    def paired(self, token: str) -> bool:
        with self.lock:
            return token in self.tokens


STATE = State()


def rpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def rpc_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _run_turn(turn_id: str) -> None:
    """Simulate model work: progress events, then a completed echo reply."""
    with STATE.lock:
        turn = STATE.turns.get(turn_id)
        if not turn:
            return
        prompt = turn["prompt"]
        session = turn["session"]
    steps = ["理解任务", "整理回复"]
    for index, step in enumerate(steps, 1):
        time.sleep(0.15)
        with STATE.lock:
            turn = STATE.turns.get(turn_id)
            if not turn or turn["state"] == "cancelled":
                return
            turn["events"].append({"type": "turn/progress", "seq": len(turn["events"]) + 1,
                                   "text": step, "ts": time.time()})
    time.sleep(0.1)
    with STATE.lock:
        turn = STATE.turns.get(turn_id)
        if not turn or turn["state"] == "cancelled":
            return
        text = "连接成功" if "连接验证" in prompt else "回声：%s" % prompt[:200]
        turn["state"] = "completed"
        turn["ok"] = True
        turn["text"] = text
        turn["finished"] = time.time()
        turn["events"].append({"type": "turn/completed", "seq": len(turn["events"]) + 1,
                               "text": text, "ts": time.time()})
        sess = STATE.sessions.get(session)
        if sess is not None:
            sess["history"].append({"prompt": prompt[:200], "text": text})


def handle(method: str, params: dict, token: str):
    if method == "bridge/hello":
        return {"protocol": PROTOCOL, "name": "stub-harness", "version": "0.1.0",
                "adapter_api": 1, "capabilities": CAPABILITIES}
    if method == "bridge/capabilities":
        return {"capabilities": CAPABILITIES}
    if method == "bridge/pair":
        their_token = str(params.get("token") or "")
        if len(their_token) < 16:
            raise ValueError("pair token too short")
        with STATE.lock:
            STATE.tokens.add(their_token)
        return {"accepted": True, "harness": {"name": "stub-harness", "version": "0.1.0"}}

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
        required = ("task_id", "lease", "prompt", "mode")
        missing = [key for key in required if not params.get(key)]
        if missing:
            raise ValueError("turn/start missing: " + ",".join(missing))
        session = str((params.get("session") or {}).get("id") or "")
        with STATE.lock:
            if session not in STATE.sessions:
                raise ValueError("unknown session; call session/open first")
            turn_id = "turn-" + uuid.uuid4().hex[:16]
            STATE.turns[turn_id] = {
                "id": turn_id, "task_id": params["task_id"], "lease": params["lease"],
                "session": session, "prompt": str(params["prompt"]),
                "mode": params["mode"], "state": "running", "ok": False, "text": "",
                "events": [{"type": "turn/started", "seq": 1, "ts": time.time()}],
                "started": time.time(),
            }
        threading.Thread(target=_run_turn, args=(turn_id,), daemon=True).start()
        return {"accepted": True, "turn_id": turn_id}

    if method in ("turn/status", "turn/cancel"):
        with STATE.lock:
            turn = next((t for t in STATE.turns.values()
                         if t["id"] == params.get("turn_id")
                         and t["task_id"] == params.get("task_id")
                         and t["lease"] == params.get("lease")), None)
            if turn is None:
                raise ValueError("unknown turn or lease mismatch")
            if method == "turn/cancel":
                if turn["state"] == "running":
                    turn["state"] = "cancelled"
                    turn["events"].append({"type": "turn/cancelled", "seq": len(turn["events"]) + 1,
                                           "ts": time.time()})
                return {"cancelled": True, "state": turn["state"]}
            cursor = int(params.get("cursor") or 0)
            events = [e for e in turn["events"] if e["seq"] > cursor]
            return {
                "task_id": turn["task_id"], "lease": turn["lease"], "turn_id": turn["id"],
                "session": turn["session"], "state": turn["state"], "ok": turn["ok"],
                "text": turn["text"], "events": events,
                "cursor": turn["events"][-1]["seq"] if turn["events"] else 0,
                "elapsed": time.time() - turn["started"],
            }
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
    parser = argparse.ArgumentParser(description="Fake any-harness-bridge/1 Harness")
    parser.add_argument("--port", type=int, default=39211)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("stub harness listening on http://127.0.0.1:%d" % args.port)
    print("pairing token entropy comes from AnY; manifest example: examples/myharness.bridge.json")
    server.serve_forever()


if __name__ == "__main__":
    main()
