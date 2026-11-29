// Test-only runner: wires the real worker.js to a scripted fake desktop host
// over real HTTP, so Python e2e tests can exercise the whole wire path without
// a Claude Code installation. Not part of the shipped mod.
//
// Usage: node tests/claude_mod_fake_host.js --server http://127.0.0.1:PORT --key KEY

const { createWorker } = require('../harness-mods/any-bridge/hooks/worker.js')

function arg(name) {
  const index = process.argv.indexOf('--' + name)
  return index >= 0 ? process.argv[index + 1] : ''
}

let lastText = ''
const host = {
  async submitPrompt(text) {
    lastText = '[假桌面会话执行] ' + text.slice(-40)
    return {}
  },
  waitTurn() {
    // The real mod reports $.session.id — the genuine native session. The fake
    // host must report the same session it registered with, or the server rightly
    // rejects the reply as a session swap.
    return new Promise(resolve => setTimeout(() => resolve({ isAborted: false, session: arg('session') }), 300))
  },
  async abortTurn() {},
  async readReply() { return lastText },
  status() {},
}

const worker = createWorker({
  server: arg('server'),
  key: arg('key'),
  device: 'fake desktop host',
  room: arg('room'),
  nativeSession: arg('session'),
  bindingChallenge: arg('challenge'),
  host,
  log: line => console.log('[worker]', line),
})

process.on('SIGTERM', () => { worker.stop(); process.exit(0) })
process.on('SIGINT', () => { worker.stop(); process.exit(0) })

worker.start().catch(error => {
  console.error('[worker] exited:', error && error.message)
  process.exit(1)
})
