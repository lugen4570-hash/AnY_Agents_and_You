"""Debate endpoints, blind first round, turn skipping, continuation and termination."""

import threading
import unittest
from unittest.mock import patch

import test_multiroom as support

from bridge import debate


class DebateTests(unittest.TestCase):
    def setUp(self):
        self.room = support.R.rooms.create("论道测试", "", support.WD, participants=["codex", "claude"])
        self.calls = []
        self.calls_lock = threading.Lock()

    def start(self, **options):
        return support.call("POST", support.rp(self.room, "debate/start"), {"topic": "议题", **options})

    def cont(self, **options):
        return support.call("POST", support.rp(self.room, "debate/continue"), options)

    def state(self):
        return support.call("GET", support.rp(self.room, "state"))[1]["debate"]

    def reply(self, ai, prompt, sid, images, mode, room):
        with self.calls_lock:
            self.calls.append((ai, prompt, mode))
        answer = "最终答复" if "【论道最终回答】" in prompt else f"{ai} 的观点 @用户 @codex\n{debate.READY}"
        return True, answer, sid or f"{ai}-debate-session", []

    def test_zero_rounds_only_calls_moderator(self):
        with patch.object(support.R, "ai_caller", self.reply):
            self.assertEqual(self.start(max_rounds=0, moderator="claude")[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual([ai for ai, _, _ in self.calls], ["claude"])
        self.assertEqual(self.state()["completed_rounds"], 0)
        self.assertEqual(self.state()["status"], "completed")
        self.assertEqual(self.room.messages[-1]["origin"], "debate-summary")

    def test_agreement_waits_for_minimum_and_turns_are_read_only(self):
        self.room.set_mode("work")
        with patch.object(support.R, "ai_caller", self.reply):
            self.assertEqual(self.start(min_rounds=2, max_rounds=5)[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual({ai for ai, _, _ in self.calls[:2]}, {"codex", "claude"})
        self.assertEqual([ai for ai, _, _ in self.calls[2:]], ["codex", "claude", "codex"])
        self.assertTrue(all(mode == "discuss" for _, _, mode in self.calls))
        self.assertNotIn("codex 的观点", self.calls[0][1])
        self.assertNotIn("claude 的观点", self.calls[0][1])
        self.assertNotIn("codex 的观点", self.calls[1][1])
        self.assertNotIn("claude 的观点", self.calls[1][1])
        self.assertIn("claude 的观点", self.calls[2][1])
        self.assertIn("codex 的观点", self.calls[3][1])
        self.assertEqual(self.state()["completed_rounds"], 2)
        self.assertTrue(all(debate.READY not in msg["text"] for msg in self.room.messages))
        self.assertTrue(all(debate.PASS not in msg["text"] for msg in self.room.messages))

    def test_first_round_is_blind_and_parallel(self):
        barrier = threading.Barrier(2, timeout=3)
        seen_in_r1 = {}

        def blind_caller(ai, prompt, sid, images, mode, room):
            with self.calls_lock:
                self.calls.append((ai, prompt, mode))
            if "（独立表态）" in prompt:
                barrier.wait()
                seen_in_r1[ai] = prompt
                answer = f"{ai} 首轮独立看法"
            elif "【论道最终回答】" in prompt:
                answer = "盲发总结"
            else:
                answer = f"{ai} 次轮回应\n{debate.READY}"
            return True, answer, sid or f"{ai}-debate-session", []

        with patch.object(support.R, "ai_caller", blind_caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=2)[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual(set(seen_in_r1), {"codex", "claude"})
        self.assertNotIn("首轮独立看法", seen_in_r1["codex"])
        self.assertNotIn("首轮独立看法", seen_in_r1["claude"])
        debate_msgs = [m for m in self.room.messages if m.get("origin") == "debate"]
        self.assertEqual([(m["speaker"], m["text"]) for m in debate_msgs[:2]],
                         [("codex", "codex 首轮独立看法"), ("claude", "claude 首轮独立看法")])

    def test_opening_round_holds_live_progress_and_posts_until_all_agents_finish(self):
        progress_written, release_round = threading.Event(), threading.Event()
        second_round = []

        def caller(ai, prompt, sid, images, mode, room):
            if "（独立表态）" in prompt:
                if ai == "codex":
                    room.push_live(ai, {"live": "首轮实时观点"})
                    room.post_progress(ai, "首轮中途发帖", [])
                    room.handle_message(ai, "首轮外部发帖", origin="external")
                    progress_written.set()
                release_round.wait(8)
                return True, f"{ai} 的独立观点", sid or ai, []
            if "【论道第 2 轮】" in prompt:
                second_round.append(prompt)
            return True, f"{ai} 的后续答复\n{debate.READY}", sid or ai, []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=2, max_rounds=2)[0], 200)
            try:
                self.assertTrue(progress_written.wait(5))
                reply = support.call("GET", support.rp(self.room, "state"))[1]
                self.assertIn("codex", reply["running"])
                self.assertNotIn("codex", reply["live"])
                with self.room.lock:
                    self.assertFalse(any("首轮" in m["text"] or m.get("origin") == "debate" for m in self.room.messages))
            finally:
                release_round.set()
            self.assertTrue(support.idle(self.room))

        texts = [m["text"] for m in self.room.messages]
        self.assertIn("首轮中途发帖", texts)
        self.assertIn("首轮外部发帖", texts)
        first = next(m for m in self.room.messages if m["text"] == "codex 的独立观点")
        self.assertIn("首轮实时观点", first["progress"])
        self.assertTrue(any("codex 的独立观点" in prompt for prompt in second_round))

    def test_agent_can_skip_turn_until_new_objection_while_counting_rounds(self):
        counts = {"codex": 0, "claude": 0}

        def skip_caller(ai, prompt, sid, images, mode, room):
            if "【论道最终回答】" in prompt:
                return True, "最终总结", sid or f"{ai}-s", []
            counts[ai] += 1
            n = counts[ai]
            if ai == "codex":
                if n == 1:
                    return True, "codex 初稿", sid or "codex-s", []
                if n == 2:
                    return True, debate.PASS, sid or "codex-s", []
                return True, f"codex 看到新异议后补充\n{debate.READY}", sid or "codex-s", []
            if n == 1:
                return True, "claude 初稿", sid or "claude-s", []
            if n == 2:
                return True, "claude 提出新反驳", sid or "claude-s", []
            return True, debate.PASS, sid or "claude-s", []

        with patch.object(support.R, "ai_caller", skip_caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=3)[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual(self.state()["completed_rounds"], 3)
        self.assertEqual(self.state()["status"], "completed")
        codex_msgs = [m["text"] for m in self.room.messages if m["speaker"] == "codex" and m.get("origin") == "debate"]
        self.assertEqual(codex_msgs, ["codex 初稿", "codex 看到新异议后补充"])
        skip_notes = [m["text"] for m in self.room.messages if m["speaker"] == "系统" and "跳过发言" in m["text"]]
        self.assertTrue(any("codex 第 2 轮无异议，跳过发言" in t for t in skip_notes))
        self.assertTrue(any("claude 第 3 轮无异议，跳过发言" in t for t in skip_notes))

    def test_continue_debate_with_user_feedback(self):
        self.assertEqual(self.cont(feedback="还没有历史论道")[0], 409)

        def caller(ai, prompt, sid, images, mode, room):
            with self.calls_lock:
                self.calls.append((ai, prompt, mode))
            if "【论道最终回答】" in prompt:
                return True, f"总结第 {len(self.calls)} 次", sid or f"{ai}-s", []
            return True, f"{ai} 表态\n{debate.READY}", sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=1)[0], 200)
            self.assertTrue(support.idle(self.room))
            self.assertEqual(self.state()["completed_rounds"], 1)
            self.assertEqual(self.cont(feedback="   ")[0], 409)
            status, payload = self.cont(feedback="我不满意方案A，请补充安全性分析", min_rounds=1, max_rounds=2)
            self.assertEqual(status, 200)
            self.assertEqual(payload["debate"]["status"], "running")
            self.assertTrue(support.idle(self.room))

        self.assertEqual(self.state()["completed_rounds"], 2)
        self.assertEqual(self.state()["status"], "completed")
        feedback_msgs = [m for m in self.room.messages if m.get("origin") == "debate-feedback"]
        self.assertEqual(len(feedback_msgs), 1)
        self.assertEqual(feedback_msgs[0]["speaker"], "你")
        self.assertIn("补充安全性分析", feedback_msgs[0]["text"])
        cont_prompts = [p for _, p, _ in self.calls if "基于用户反馈独立表态" in p]
        self.assertEqual(len(cont_prompts), 2)
        self.assertTrue(all("补充安全性分析" in p for p in cont_prompts))
        self.assertIn("请回应用户本次补充的意见", self.calls[-1][1])
        self.assertIn("补充安全性分析", self.calls[-1][1])

    def test_unlimited_debate_can_finish_after_minimum(self):
        running, release = threading.Event(), threading.Event()

        def disagree(ai, prompt, sid, images, mode, room):
            if not self.calls:
                running.set()
                release.wait(5)
            ok, answer, session, edits = self.reply(ai, prompt, sid, images, mode, room)
            return ok, answer.removesuffix(debate.READY), session, edits

        with patch.object(support.R, "ai_caller", disagree):
            self.assertEqual(self.start(min_rounds=1, max_rounds=None)[0], 200)
            try:
                self.assertTrue(running.wait(5))
                self.assertEqual(self.start(max_rounds=0)[0], 409)
                self.assertEqual(self.cont(feedback="运行中不能继续")[0], 409)
                status, payload = support.call("POST", support.rp(self.room, "debate/finish"), {})
                self.assertEqual(status, 200)
                self.assertTrue(payload["debate"]["finish_requested"])
            finally:
                release.set()
            self.assertTrue(support.idle(self.room))
        self.assertEqual(self.state()["completed_rounds"], 1)
        self.assertEqual(self.state()["status"], "completed")

    def test_maximum_stops_debate_without_agreement(self):
        def disagree(ai, prompt, sid, images, mode, room):
            ok, answer, session, edits = self.reply(ai, prompt, sid, images, mode, room)
            return ok, answer.removesuffix(debate.READY), session, edits

        with patch.object(support.R, "ai_caller", disagree):
            self.assertEqual(self.start(min_rounds=2, max_rounds=1)[0], 409)
            self.assertEqual(self.start(max_rounds=1)[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self.state()["completed_rounds"], 1)
        self.assertEqual(self.state()["status"], "completed")

    def test_blind_round_exposes_blind_done_and_blind_pending_in_state(self):
        codex_done, release_claude = threading.Event(), threading.Event()

        def caller(ai, prompt, sid, images, mode, room):
            if "（独立表态）" in prompt:
                if ai == "codex":
                    return True, "codex 独立表态", sid or "codex-s", []
                codex_done.wait(5)
                release_claude.wait(5)
                return True, "claude 独立表态", sid or "claude-s", []
            return True, f"{ai} 总结\n{debate.READY}", sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=1)[0], 200)
            try:
                deadline = threading.Event()
                seen = None
                for _ in range(100):
                    st = self.state()
                    if st and st.get("blind_active") and st.get("blind_done") == ["codex"]:
                        seen = st
                        codex_done.set()
                        break
                    deadline.wait(0.05)
                self.assertIsNotNone(seen, "blind_done should expose codex while waiting for claude")
                self.assertEqual(seen["blind_pending"], ["claude"])
            finally:
                codex_done.set()
                release_claude.set()
            self.assertTrue(support.idle(self.room))
        final = self.state()
        self.assertFalse(final["blind_active"])
        self.assertEqual(final["blind_done"], [])
        self.assertEqual(final["blind_pending"], [])

    def test_blind_round_preserves_completed_reply_when_cancelled_mid_round(self):
        claude_started, release_claude = threading.Event(), threading.Event()

        def caller(ai, prompt, sid, images, mode, room):
            if ai == "codex":
                return True, "codex 已完成的首轮观点", sid or "codex-s", []
            claude_started.set()
            release_claude.wait(5)
            return False, "claude 被你打断了", sid or "claude-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=2)[0], 200)
            try:
                self.assertTrue(claude_started.wait(5))
                for _ in range(100):
                    st = self.state()
                    if st and st.get("blind_done") == ["codex"]:
                        break
                    threading.Event().wait(0.05)
                self.room.stop_ais(["claude"])
            finally:
                release_claude.set()
            self.assertTrue(support.idle(self.room))
        self.assertEqual(self.state()["status"], "cancelled")
        codex_msgs = [m["text"] for m in self.room.messages if m["speaker"] == "codex" and m.get("origin") == "debate"]
        self.assertEqual(codex_msgs, ["codex 已完成的首轮观点"])

    def test_blind_round_aborts_peer_on_failure_and_preserves_completed_reply(self):
        claude_started, claude_aborted = threading.Event(), threading.Event()
        orig_interrupt = self.room._interrupt_turns

        def spy_interrupt(running, targets, revoked=False):
            if "claude" in targets:
                claude_aborted.set()
            return orig_interrupt(running, targets, revoked=revoked)

        def caller(ai, prompt, sid, images, mode, room):
            if ai == "codex":
                claude_started.wait(5)
                return False, "codex 接不上原会话", sid or "codex-s", []
            claude_started.set()
            claude_aborted.wait(5)
            return False, "stopped", sid or "claude-s", []

        with patch.object(support.R, "ai_caller", caller), \
             patch.object(self.room, "_interrupt_turns", side_effect=spy_interrupt):
            self.assertEqual(self.start(min_rounds=1, max_rounds=2)[0], 200)
            self.assertTrue(claude_aborted.wait(5), "peer should be aborted immediately when codex fails")
            self.assertTrue(support.idle(self.room))
        self.assertEqual(self.state()["status"], "failed")
        sys_texts = [m["text"] for m in self.room.messages if m["speaker"] == "系统"]
        self.assertTrue(any("提前中止" in t and "claude" in t for t in sys_texts))
        self.assertFalse(any("claude 被你打断了" in t for t in sys_texts))

    def test_blind_first_false_runs_sequentially_and_posts_immediately(self):
        with patch.object(support.R, "ai_caller", self.reply):
            self.assertEqual(self.start(min_rounds=1, max_rounds=1, blind_first=False)[0], 200)
            self.assertTrue(support.idle(self.room))
        self.assertEqual([ai for ai, _, _ in self.calls], ["codex", "claude", "codex"])
        self.assertIn("codex 的观点", self.calls[1][1])
        self.assertEqual(self.state()["status"], "completed")

    def test_mention_during_active_debate_notifies_user(self):
        started, release = threading.Event(), threading.Event()

        def caller(ai, prompt, sid, images, mode, room):
            started.set()
            release.wait(5)
            return True, f"{ai} 观点\n{debate.READY}", sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=1)[0], 200)
            try:
                self.assertTrue(started.wait(5))
                self.room.handle_message("你", "@codex 怎么不说话")
                sys_texts = [m["text"] for m in self.room.messages if m["speaker"] == "系统"]
                self.assertTrue(any("论道进行中" in t and "codex" in t for t in sys_texts))
            finally:
                release.set()
            self.assertTrue(support.idle(self.room))

    def test_min_effective_rounds_forbids_skip_and_probes_once(self):
        prompts_seen = []
        counts = {"codex": 0, "claude": 0}

        def caller(ai, prompt, sid, images, mode, room):
            with self.calls_lock:
                prompts_seen.append((ai, prompt))
                counts[ai] += 1
                n = counts[ai]
            if "【论道最终回答】" in prompt:
                return True, "最终总结", sid or f"{ai}-s", []
            if ai == "codex" and n == 2:
                return True, debate.PASS, sid or "codex-s", []
            if "暂不允许跳过" in prompt:
                return True, "codex 挑出一条边界反例", sid or "codex-s", []
            if n >= 3:
                return True, debate.READY, sid or f"{ai}-s", []
            return True, f"{ai} 第{n}轮实质分析", sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=4, min_effective_rounds=2)[0], 200)
            self.assertTrue(support.idle(self.room))

        st = self.state()
        self.assertEqual(st["effective_rounds"], 2)
        self.assertEqual(st["completed_rounds"], 3)
        self.assertEqual(st["status"], "completed")
        r1_r2_prompts = [p for _, p in prompts_seen if "第 1 轮" in p or "第 2 轮" in p]
        self.assertTrue(r1_r2_prompts)
        self.assertTrue(all(debate.PASS not in p and debate.READY not in p for p in r1_r2_prompts))
        self.assertTrue(any("最刁钻的边界条件" in p for _, p in prompts_seen))
        r3_prompts = [p for _, p in prompts_seen if "【论道第 3 轮】" in p]
        self.assertTrue(r3_prompts and all(debate.PASS in p for p in r3_prompts))
        self.assertTrue(any("codex 挑出一条边界反例" == m["text"] for m in self.room.messages))

    def test_all_skip_after_probe_does_not_count_effective_round_and_respects_max(self):
        counts = {"codex": 0, "claude": 0}

        def caller(ai, prompt, sid, images, mode, room):
            if "【论道最终回答】" in prompt:
                return True, "上限总结", sid or f"{ai}-s", []
            counts[ai] += 1
            if counts[ai] == 1:
                return True, f"{ai} 首轮表态", sid or f"{ai}-s", []
            return True, debate.PASS, sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=2, min_effective_rounds=2)[0], 200)
            self.assertTrue(support.idle(self.room))

        st = self.state()
        self.assertEqual(st["completed_rounds"], 2)
        self.assertEqual(st["effective_rounds"], 1)
        self.assertEqual(st["status"], "completed")
        self.assertTrue(any("未计入有效讨论轮数" in m["text"] for m in self.room.messages if m["speaker"] == "系统"))

    def test_min_effective_rounds_validation_blind_probe_and_continue(self):
        self.assertEqual(self.start(min_rounds=1, max_rounds=1, min_effective_rounds=2)[0], 409)
        self.assertEqual(self.start(min_rounds=0, max_rounds=2, min_effective_rounds=-1)[0], 409)
        counts = {"codex": 0, "claude": 0}

        def caller(ai, prompt, sid, images, mode, room):
            if "【论道最终回答】" in prompt:
                return True, "总结", sid or f"{ai}-s", []
            counts[ai] += 1
            if ai == "codex" and counts[ai] == 1:
                return True, debate.PASS, sid or "codex-s", []
            if "暂不允许跳过" in prompt:
                return True, f"{ai} 盲发补刺", sid or f"{ai}-s", []
            return True, f"{ai} 实质发言", sid or f"{ai}-s", []

        with patch.object(support.R, "ai_caller", caller):
            self.assertEqual(self.start(min_rounds=1, max_rounds=1, min_effective_rounds=1)[0], 200)
            self.assertTrue(support.idle(self.room))
            self.assertEqual(self.state()["effective_rounds"], 1)
            self.assertTrue(any(m["text"] == "codex 盲发补刺" for m in self.room.messages))
            status, payload = self.cont(feedback="继续追问", min_rounds=1, max_rounds=1, min_effective_rounds=1)
            self.assertEqual(status, 200)
            self.assertEqual(payload["debate"]["min_effective_rounds"], 2)
            self.assertTrue(support.idle(self.room))
        self.assertEqual(self.state()["effective_rounds"], 2)


if __name__ == "__main__":
    unittest.main()
