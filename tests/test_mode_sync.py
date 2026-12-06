"""Mode switches must reach agents with persistent sessions, and finished turns record how long they ran."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r'''
import tempfile, time
from unittest.mock import patch
from bridge import common, room as R

for m in ('work', 'discuss'):
    assert '【当前模式】' in common.mode_text(m)
    assert common.current_mode_line(m).startswith('【当前模式】')

calls = []
def reply(ai, prompt, sid, imgs, mode, room):
    calls.append((mode, prompt))
    return True, '收到', sid or 'sess-1', []

def interrupted(ai, prompt, sid, imgs, mode, room):
    calls.append((mode, prompt))
    return False, '被打断', sid or 'sess-1', []

def turn(r, text):
    r.add_message('你', '@claude ' + text)
    r.enqueue('claude', user=True, source=len(r.messages) - 1)
    deadline = time.time() + 10
    while time.time() < deadline and r.busy_for():
        time.sleep(0.02)
    assert not r.busy_for()
    return calls[-1]

with tempfile.TemporaryDirectory() as wd:
    with patch('bridge.agents.prewarm'):
        r = R.rooms.create('mode sync', '', wd, participants=['claude'])
    r.meta.setdefault('permissions', {})['claude'] = {
        'read': True, 'post': True, 'trigger': True, 'board': True, 'files': True, 'work': True}
    R.ai_caller = reply
    turn(r, 'first')
    assert r.set_mode('work')[0]
    mode, prompt = turn(r, 'now work')
    assert mode == 'work' and '【AnY 模式与权限已更新】当前为干活模式' in prompt, prompt
    reply_msg = [m for m in r.messages if m['speaker'] == 'claude'][-1]
    assert isinstance(reply_msg.get('duration'), int) and reply_msg['duration'] >= 1, reply_msg

    # Unchanged mode still tells the session which mode is current.
    mode, prompt = turn(r, 'still work')
    assert prompt.startswith('【当前模式】干活模式'), prompt

    # A discuss turn that was interrupted may already have reached the session; switching back must be announced.
    assert r.set_mode('discuss')[0]
    R.ai_caller = interrupted
    mode, prompt = turn(r, 'misclick discuss')
    assert mode == 'discuss' and '当前为讨论模式' in prompt, prompt
    R.ai_caller = reply
    assert r.set_mode('work')[0]
    mode, prompt = turn(r, 'back to work')
    assert mode == 'work' and '【AnY 模式与权限已更新】当前为干活模式' in prompt, prompt
print('ok')
'''


class ModeSyncTests(unittest.TestCase):
    def test_mode_switch_reaches_session_and_turn_duration_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, ROUNDTABLE_LOG_DIR=tmp, PYTHONIOENCODING='utf-8')
            result = subprocess.run([sys.executable, '-c', SCRIPT], cwd=ROOT, env=env, capture_output=True,
                                    text=True, encoding='utf-8', timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('ok', result.stdout)


if __name__ == '__main__':
    unittest.main()
