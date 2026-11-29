// AnY member-protocol worker for the Claude Code mod, host-agnostic.
//
// The worker long-polls AnY's member endpoints (the same protocol the portable
// connector and MCP standby use) and executes each leased task inside the live
// desktop session through the host adapter:
//
//   submitPrompt(text)  inject the prompt into the open session ($.prompt.submit)
//   waitTurn()          resolves {isAborted} when the running turn ends (turn.complete)
//   abortTurn()         cancel the running turn ($.turn.abort)
//   readReply()         last assistant text of the session ($.session.messages)
//   status(text)        small user-facing line ($.ui.status), optional
//
// Hard rules, mirroring bridge/adapter_runtime.py:
//   - one turn at a time, structurally: a new prompt is submitted only after the
//     previous turn completed (the host also refuses overlap, we do not rely on it)
//   - a task is answered exactly once, with its lease; cancellation stops the turn
//     cooperatively and a stopped task is never answered late
//   - refusal honesty: after a user interrupt the host refuses machine input until
//     the user types; bounded retries, then the task fails with the honest reason
//
// This file never touches the Claude Code mods API directly; register.js wires it.

const REFUSED_STOPPED = 'the session was stopped and nobody has sent input since'
const REFUSED_DROPPED = 'was removed from the queue before it ran'
const MAX_SUBMIT_RETRIES = 3

function isRefusal(reason) {
  return typeof reason === 'string' &&
    (reason.includes(REFUSED_STOPPED) || reason.includes(REFUSED_DROPPED))
}

function createWorker(options) {
  const server = String(options.server || '').replace(/\/+$/, '')
  const key = String(options.key || '')
  const workerId = options.worker || ('mod-' + Math.random().toString(16).slice(2, 18))
  const device = options.device || 'Claude Code 桌面会话'
  const host = options.host
  const fetchImpl = options.fetchImpl || fetch
  const log = options.log || (() => {})
  const pollSeconds = options.pollSeconds ?? 5
  const heartbeatSeconds = options.heartbeatSeconds ?? 5
  const retryDelayMs = options.retryDelayMs ?? 1500

  if (!server) throw new Error('missing server')
  if (!key) throw new Error('missing key')
  if (!host) throw new Error('missing host adapter')

  let stopped = false
  let connected = false
  // Scoped (desktop-takeover) registration: when the user initiates a takeover
  // in the room, the worker connects with room/native_session/binding_challenge
  // and must carry the returned binding token on every later call.
  const scope = String(options.room || '')
  const nativeSession = String(options.nativeSession || '')
  const bindingChallenge = String(options.bindingChallenge || '')
  let bindingToken = ''

  async function api(action, body, timeoutMs) {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), timeoutMs || 30000)
    let response
    try {
      response = await fetchImpl(server + '/api/external/member/' + action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
        body: JSON.stringify(Object.assign({ worker: workerId }, body || {})),
        signal: controller.signal,
      })
    } finally {
      clearTimeout(timer)
    }
    const text = await response.text()
    let data = {}
    try { data = JSON.parse(text) } catch { /* keep raw-ish */ }
    if (!response.ok) {
      const error = new Error(data.error || ('HTTP ' + response.status))
      error.code = response.status
      throw error
    }
    return data
  }

  function taskApi(action, task, body, timeoutMs) {
    const merged = Object.assign({ task: task.id, lease: task.lease }, body || {})
    if (scope) { merged.room = scope; merged.binding_token = bindingToken }
    return api(action, merged, timeoutMs || 10000)
  }

  // Submit with bounded retry on interruption-refusals. Returns the drop reason
  // when the prompt never got in, empty string when it was accepted.
  async function submitWithRetry(text) {
    let attempts = 0
    while (attempts < MAX_SUBMIT_RETRIES && !stopped) {
      attempts += 1
      let drop = ''
      try {
        const result = await host.submitPrompt(text)
        drop = (result && result.drop) || ''
      } catch (error) {
        drop = String((error && error.message) || error)
      }
      if (!drop) return ''
      if (!isRefusal(drop)) return drop   // not interrupt-related: honest failure, no retry
      log('提交被桌面端拒绝（用户中断后等待用户输入），稍后重试：' + drop)
      await new Promise(resolve => setTimeout(resolve, retryDelayMs))
    }
    return '桌面端会话被用户中断，等待用户在会话里输入后才能继续'
  }

  // Execute one leased task. Exactly one reply attempt is made for accepted work;
  // a cancelled task aborts the turn cooperatively and is never answered.
  async function execute(task) {
    const drop = await submitWithRetry(task.prompt || '')
    if (drop) {
      await safeReply(task, { ok: false, text: '无法把任务提交进桌面端会话：' + drop, session: '' })
      return
    }
    // Turn is running. Race turn completion against heartbeat liveness: when the
    // lease dies (cancel/timeout/restart), abort the turn and do not answer.
    let heartbeatDead = null
    let turnOpen = true
    const heartbeat = (async () => {
      while (!stopped && turnOpen) {
        await new Promise(resolve => setTimeout(resolve, heartbeatSeconds * 1000))
        if (!turnOpen) return
        try {
          await taskApi('heartbeat', task)
        } catch (error) {
          // Set the flag before aborting so the completed-aborted turn is
          // attributed to the dead lease, then cancel promptly rather than
          // waiting out the turn.
          heartbeatDead = error
          host.abortTurn().catch(() => {})
          return
        }
      }
    })()
    heartbeat.catch(() => {})

    const outcome = await host.waitTurn()
    turnOpen = false
    if (heartbeatDead) {
      await host.abortTurn().catch(() => {})
      log('任务租约已失效，已取消桌面端 turn，不再回复（HTTP ' + (heartbeatDead.code || '?') + '）')
      return
    }
    if (outcome && outcome.isAborted) {
      await safeReply(task, { ok: false, text: '桌面端 turn 被中断（用户停止或会话取消）', session: '' })
      return
    }
    let text = ''
    try {
      text = (await host.readReply()) || ''
    } catch (error) {
      text = ''
    }
    if (!text.trim()) {
      await safeReply(task, { ok: false, text: '桌面端 turn 结束但没有可读回复', session: '' })
      return
    }
    await safeReply(task, { ok: true, text, session: String((outcome && outcome.session) || '') })
  }

  async function safeReply(task, answer) {
    try {
      await taskApi('reply', task, answer)
    } catch (error) {
      // A refused reply means the task is already gone server-side; never retry
      // into a different lease — the room has moved on.
      log('回复被拒绝（任务已失效，不重复执行）：' + error.message)
    }
  }

  async function loop() {
    let backoff = 2
    while (!stopped) {
      try {
        if (!connected) {
          const hello = { device, workdir: '', allow_work: false, transport: 'standby' }
          if (scope) {
            hello.room = scope
            hello.native_session = nativeSession
            hello.binding_challenge = bindingChallenge
            if (bindingToken) hello.binding_token = bindingToken
          }
          const registration = await api('connect', hello)
          if (scope && registration && registration.binding_token) bindingToken = registration.binding_token
          connected = true
          log('已连接会议室，等待任务')
          if (host.status) host.status('AnY：已连接，等待任务')
        }
        const poll = { timeout: pollSeconds }
        if (scope) { poll.room = scope; poll.binding_token = bindingToken }
        const result = await api('receive', poll, (pollSeconds + 10) * 1000)
        backoff = 2
        if (result && (result.release || result.stopped)) {
          log('会议室请求释放此会话，待命结束')
          if (host.status) host.status('AnY：会话已交还，待命结束')
          stopped = true
          return
        }
        const task = result && result.task
        if (task && task.id && task.lease) {
          if (host.status) host.status('AnY：正在会话里执行任务…')
          await execute(task)
          if (host.status) host.status('AnY：等待任务')
        }
      } catch (error) {
        if (stopped) return
        connected = false
        log('连接中断（' + error.message + '），' + backoff + ' 秒后重连')
        await new Promise(resolve => setTimeout(resolve, backoff * 1000))
        backoff = Math.min(backoff * 2, 60)
      }
    }
  }

  return {
    workerId,
    async start() {
      stopped = false
      await loop()
    },
    stop() {
      stopped = true
      if (connected) {
        api('disconnect', {}, 5000).catch(() => {})
        connected = false
      }
    },
    // exposed for tests
    _api: api,
    _execute: execute,
  }
}

module.exports = { createWorker, isRefusal }
