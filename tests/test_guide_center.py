"""Unit tests for Desktop In-App Guide Center, animated demos, and Spotlight Walkthrough engine."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node is required for frontend UI unit tests')
class GuideCenterTests(unittest.TestCase):
    def run_node(self, script):
        locale = "Object.defineProperty(globalThis, 'navigator', {value: {language: 'zh-CN'}});\n"
        result = subprocess.run(
            ['node', '-e', locale + script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_guide_modules_catalog_and_demo_scenes(self):
        self.run_node(r'''
const assert = require('assert/strict');
const g = require('./static/guide-center.js');

const expectedIds = [
  'quickstart',
  'collab',
  'debate',
  'safety',
  'models-skills',
  'remote-invite',
  'board-shortcuts',
];
assert.deepEqual(g.GUIDE_MODULES.map(m => m.id), expectedIds);
assert.ok(Array.isArray(g.QUICK_TOUR_STEPS) && g.QUICK_TOUR_STEPS.length >= 6);

for (const mod of g.GUIDE_MODULES) {
  assert.ok(mod.title && mod.titleEn, `${mod.id} missing bilingual title`);
  assert.ok(mod.summary && mod.summaryEn, `${mod.id} missing bilingual summary`);
  assert.equal(mod.demoSteps.length, 4, `${mod.id} must have 4 demoSteps`);
  assert.ok(mod.tutorial && mod.tutorial.steps.length >= 3, `${mod.id} must have tutorial steps`);
  assert.ok(mod.tutorial.tips.length >= 1, `${mod.id} must have tutorial tips`);
  assert.ok(Array.isArray(mod.tourSteps) && mod.tourSteps.length >= 2, `${mod.id} must have spotlight tour steps`);
  assert.ok(mod.deepAction && mod.deepAction.id, `${mod.id} must define deepAction`);
  for (let i = 0; i < 4; i++) {
    const zh = g.renderDemoStageHtml(mod.id, i, 'zh-CN');
    const en = g.renderDemoStageHtml(mod.id, i, 'en');
    assert.ok(zh.includes('data-demo-step="' + i + '"'), `${mod.id} step ${i} zh missing marker`);
    assert.ok(en.includes('data-demo-step="' + i + '"'), `${mod.id} step ${i} en missing marker`);
    assert.ok(zh.length > 80 && en.length > 80, `${mod.id} step ${i} stage too thin`);
  }
}

assert.equal(g.filterGuideModules('', 'zh-CN').length, 7);
assert.ok(g.filterGuideModules('论道', 'zh-CN').some(m => m.id === 'debate'));
assert.ok(g.filterGuideModules('/undo', 'zh-CN').some(m => m.id === 'safety'));
assert.ok(g.filterGuideModules('handoff', 'en').some(m => m.id === 'models-skills'));
''')

    def test_demo_controller_step_controls_and_reduced_motion(self):
        self.run_node(r'''
const assert = require('assert/strict');
const g = require('./static/guide-center.js');

const events = [];
const reduced = g.createDemoController({
  stepCount: 4,
  reducedMotion: true,
  intervalMs: 50,
  onChange: st => events.push({ ...st }),
});
assert.equal(reduced.getState().step, 0);
assert.equal(reduced.getState().playing, false, 'reducedMotion must start paused');
reduced.goTo(2);
assert.equal(reduced.getState().step, 2);
assert.equal(reduced.getState().playing, false);
reduced.next();
assert.equal(reduced.getState().step, 3);
reduced.prev();
assert.equal(reduced.getState().step, 2);
reduced.destroy();

const active = g.createDemoController({
  stepCount: 4,
  reducedMotion: false,
  intervalMs: 10000,
  onChange: () => {},
});
assert.equal(active.getState().playing, true);
active.goTo(1);
assert.equal(active.getState().step, 1);
assert.equal(active.getState().playing, false, 'manual step jump must pause auto-play');
active.play();
assert.equal(active.getState().playing, true);
active.next();
assert.equal(active.getState().step, 2);
assert.equal(active.getState().playing, false, 'manual next must pause auto-play');
active.replay();
assert.equal(active.getState().step, 0);
assert.equal(active.getState().playing, true, 'replay restarts from step 0 playing');
active.destroy();
''')

    def test_spotlight_controller_skip_jump_exit_and_missing_target_fallback(self):
        self.run_node(r'''
const assert = require('assert/strict');
const g = require('./static/guide-center.js');

let rendered = null;
let exited = null;
let completed = false;
let prepared = [];
let restored = 0;

const steps = [
  { id: 's1', target: '#visible', title: 'Step 1', body: 'Body 1', prepare: () => prepared.push('s1') },
  { id: 's2', target: '#missing', title: 'Step 2', body: 'Body 2', prepare: () => prepared.push('s2') },
  { id: 's3', target: '#visible2', title: 'Step 3', body: 'Body 3', prepare: () => prepared.push('s3') },
];

const ctrl = g.createSpotlightController({
  steps,
  resolveTarget: step => step.target === '#missing'
    ? null
    : { rect: { left: 10, top: 20, width: 100, height: 32 }, el: { id: step.target } },
  onRender: st => { rendered = st; },
  onExit: reason => { exited = reason; restored += 1; },
  onComplete: () => { completed = true; },
});

ctrl.start();
assert.equal(rendered.index, 0);
assert.equal(rendered.fallbackCentered, false);
assert.deepEqual(prepared, ['s1']);

ctrl.goTo(1);
assert.equal(rendered.index, 1);
assert.equal(rendered.fallbackCentered, true, 'missing target must degrade to centered fallback card');
assert.equal(rendered.total, 3);

ctrl.skip();
assert.equal(rendered.index, 2, 'skip advances to next step');
assert.equal(rendered.fallbackCentered, false);

ctrl.skip();
assert.equal(completed, true, 'skip on last step completes tour cleanly');

ctrl.start(1);
ctrl.exit('esc');
assert.equal(exited, 'esc');
assert.equal(ctrl.getState().active, false);
assert.ok(restored >= 1);
''')

    def test_progress_storage_handles_corrupt_and_throwing_storage(self):
        self.run_node(r'''
const assert = require('assert/strict');
const g = require('./static/guide-center.js');

const mem = new Map();
const store = {
  getItem: k => (mem.has(k) ? mem.get(k) : null),
  setItem: (k, v) => mem.set(k, String(v)),
  removeItem: k => mem.delete(k),
};

// Corrupt JSON must degrade cleanly
store.setItem('any_guide_progress_v1', '{broken-json');
const def = g.loadGuideProgress(store);
assert.deepEqual(def, { visitedModules: [], completedTours: [], lastModuleId: '' });

// Normal save / mark / reset
g.markModuleVisited('debate', store);
g.markModuleVisited('debate', store);
g.markTourCompleted('quickstart', store);
const saved = g.loadGuideProgress(store);
assert.deepEqual(saved.visitedModules, ['debate']);
assert.deepEqual(saved.completedTours, ['quickstart']);
assert.equal(saved.lastModuleId, 'debate');

g.resetGuideProgress(store);
assert.deepEqual(g.loadGuideProgress(store), { visitedModules: [], completedTours: [], lastModuleId: '' });

// Throwing storage must never throw
const brokenStore = {
  getItem: () => { throw new Error('SecurityError'); },
  setItem: () => { throw new Error('QuotaExceededError'); },
  removeItem: () => { throw new Error('SecurityError'); },
};
assert.deepEqual(g.loadGuideProgress(brokenStore), { visitedModules: [], completedTours: [], lastModuleId: '' });
assert.doesNotThrow(() => g.markModuleVisited('safety', brokenStore));
assert.doesNotThrow(() => g.resetGuideProgress(brokenStore));
''')

    def test_guide_center_css_and_timer_cleanup(self):
        css = (ROOT / 'static' / 'guide-center.css').read_text(encoding='utf-8')
        for marker in (
            '.guide-center',
            '.guide-stage',
            '.guide-spotlight-backdrop',
            '.guide-spotlight-card',
            'prefers-reduced-motion: reduce',
        ):
            self.assertIn(marker, css)
        self.run_node(r'''
const assert = require('assert/strict');
const g = require('./static/guide-center.js');

let cleared = 0;
const origSetInterval = globalThis.setInterval;
const origClearInterval = globalThis.clearInterval;
globalThis.setInterval = () => 999;
globalThis.clearInterval = id => { if (id === 999) cleared += 1; };
try {
  const host = {
    innerHTML: '',
    onclick: null,
    querySelector: () => null,
    querySelectorAll: () => [],
  };
  const inst = g.renderInSettings(host, { lang: 'zh-CN' });
  assert.ok(host.innerHTML.includes('guide-center'));
  inst.destroy();
  assert.ok(cleared >= 1, 'destroy() must clear active demo auto-play interval');
  assert.equal(host.onclick, null);
} finally {
  globalThis.setInterval = origSetInterval;
  globalThis.clearInterval = origClearInterval;
}
''')


if __name__ == '__main__':
    unittest.main()
