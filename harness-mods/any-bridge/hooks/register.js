// Claude Code mod entry: wires the AnY worker to the real mods API.
//
// Configuration (prototype pairing): the mod reads ANY_SERVER / ANY_KEY from
// the environment, or a config.json next to this file with
// {"server": "https://…", "key": "…", "device": "…"}. The key is the member
// access key AnY shows in the room's member panel. Nothing is written anywhere.

const fs = require('fs')
const path = require('path')
const { createWorker } = require('./worker.js')

// One running worker per mod load; timers stop when the module reloads.
let worker = null
// The pending waitTurn resolver, set while a task turn runs. turn.complete
// resolves it exactly once; module scope because validation refuses `$` passed
// to a function declared inside register.
let pendingTurn = null

function readConfig() {
  const file = path.join(__dirname, 'config.json')
  let stored = {}
  try {
    stored = JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch { /* absent or unreadable config is fine, env may carry it */ }
  return {
    server: process.env.ANY_SERVER || stored.server || '',
    key: process.env.ANY_KEY || stored.key || '',
    device: process.env.ANY_DEVICE || stored.device || 'Claude Code 桌面会话',
    room: process.env.ANY_ROOM || stored.room || '',
    nativeSession: process.env.ANY_SESSION || stored.native_session || '',
    bindingChallenge: process.env.ANY_CHALLENGE || stored.binding_challenge || '',
  }
}

function makeHost() {
  return {
    // Injected per-hook at call time; see register() below. The indirection
    // keeps worker.js free of mods-API imports so it stays testable in node.
    api: null,
    submitPrompt(text) {
      return this.api.promptSubmit(text)
    },
    waitTurn() {
      return new Promise(resolve => { pendingTurn = resolve })
    },
    abortTurn() {
      return this.api.abortTurn()
    },
    readReply() {
      return this.api.readReply()
    },
    status(text) {
      try { this.api.status(text) } catch { /* status is cosmetic */ }
    },
  }
}

function register(on, options) {
  const host = makeHost()

  const api = {
    async promptSubmit(text) {
      // $.prompt.submit waits for the session to be idle, then starts the turn.
      const result = await apiState.$.prompt.submit({ text })
      return { drop: (result && result.drop) || '' }
    },
    async abortTurn() {
      await apiState.$.turn.abort()
    },
    async readReply() {
      const messages = await apiState.$.session.messages()
      for (let index = messages.length - 1; index >= 0; index -= 1) {
        const message = messages[index]
        if (message && message.role === 'assistant' && typeof message.text === 'string' && message.text.trim()) {
          return message.text
        }
      }
      return ''
    },
    status(text) {
      apiState.$.ui.status(text)
    },
  }
  const apiState = { $: null }
  host.api = api

  on('session.start', async ($, e, next) => {
    apiState.$ = $
    const config = readConfig()
    if (!config.server || !config.key) {
      $.ui.status('AnY：未配置会议室地址或成员密钥（config.json 或 ANY_SERVER/ANY_KEY）')
      return next(e)
    }
    if (!worker) {
      worker = createWorker({
        server: config.server,
        key: config.key,
        device: config.device,
        room: config.room,
        nativeSession: config.nativeSession,
        bindingChallenge: config.bindingChallenge,
        host,
        fetchImpl: (url, init) => $.http.fetch(url, init).then(async response => ({
          ok: response.status >= 200 && response.status < 300,
          status: response.status,
          text: () => response.text(),
        })),
        log: line => { try { $.ui.log(line) } catch { /* logging is cosmetic */ } },
      })
      // Do not await: the worker loop outlives this hook by design.
      worker.start().catch(error => {
        try { $.ui.log('AnY 连接端退出：' + ((error && error.message) || error)) } catch { /* cosmetic */ }
      })
    }
    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    apiState.$ = $
    if (pendingTurn) {
      const resolve = pendingTurn
      pendingTurn = null
      resolve({ isAborted: Boolean(e.isAborted), session: $.session.id || '' })
    }
    return next(e)
  })

  on('session.stop', async ($, e, next) => {
    apiState.$ = $
    if (pendingTurn) {
      const resolve = pendingTurn
      pendingTurn = null
      resolve({ isAborted: true, session: '' })
    }
    return next(e)
  })
}

module.exports = { register }
