// Contract tests for harness-mods/any-bridge/hooks/worker.js.
// Run: node tests/claude_mod_contract.js
// Pins the four desktop-takeover semantics against a mock host + mock server:
// submit-into-live-session, turn-complete reply capture, cancel, serialization.

const { createWorker } = require('../harness-mods/any-bridge/hooks/worker.js')

let failures = 0
function check(name, condition, detail) {
  if (condition) {
    console.log('ok - ' + name)
  } else {
    failures += 1
    console.error('FAIL - ' + name + (detail ? ' :: ' + detail : ''))
  }
}
function sleep(ms) { return new Promise(resolve => setTimeout(resolve, ms)) }

// Mock server: serves tasks from a queue over the member protocol wire shape,
// records every call. Tasks are objects {id, lease, prompt}.
function mockServer(tasks, opts = {}) {
  const calls = { connect: 0, receive: 0, reply: [], heartbeat: [], disconnect: 0 }
  const fetchImpl = async (url, init) => {
    const action = url.split('/').pop()
    const body = JSON.parse(init.body)
    const reply = (status, data) => ({
      ok: status >= 200 && status < 300,
      status,
      text: async () => JSON.stringify(data),
    })
    if (action === 'connect') { calls.connect += 1; return reply(200, { ok: true }) }
    if (action === 'receive') {
      calls.receive += 1
      // Simulate a real long-poll: yield to the event loop so timers (turn
      // completion, sleeps) can fire; an instant mock starves them in node.
      await new Promise(resolve => setTimeout(resolve, 15))
      const task = tasks.length ? tasks.shift() : null
      return reply(200, { task })
    }
    if (action === 'reply') {
      calls.reply.push(body)
      if (body.deadLease) return reply(410, { error: 'gone' })
      return reply(200, { ok: true })
    }
    if (action === 'heartbeat') {
      calls.heartbeat.push(body)
      if (opts.dieOnHeartbeat && opts.dieOnHeartbeat.has(body.task)) return reply(410, { error: 'lease dead' })
      return reply(200, { ok: true })
    }
    if (action === 'disconnect') { calls.disconnect += 1; return reply(200, { ok: true }) }
    return reply(404, { error: 'unknown' })
  }
  return { calls, fetchImpl }
}

// Mock host: scriptable turn behavior. answer(text) auto-completes the turn
// with a reply after `delay` ms. Records submissions and aborts.
function mockHost(behavior = {}) {
  const state = {
    submitted: [],
    aborts: 0,
    turnActive: false,
    overlapDetected: false,
    drops: behavior.drops || [],       // queued refusal reasons for submitPrompt
    replyText: behavior.replyText ?? '桌面端回答',
    turnDelay: behavior.turnDelay ?? 30,
    autoComplete: behavior.autoComplete ?? true,
  }
  const host = {
    async submitPrompt(text) {
      if (state.turnActive) state.overlapDetected = true
      if (state.drops.length) return { drop: state.drops.shift() }
      state.submitted.push(text)
      state.turnActive = true
      return {}
    },
    waitTurn() {
      return new Promise(resolve => {
        if (!state.autoComplete) { state.pendingResolve = resolve; return }
        setTimeout(() => {
          state.turnActive = false
          resolve({ isAborted: Boolean(state.abortTurns), session: 'sess-1' })
          state.abortTurns = false
        }, state.turnDelay)
      })
    },
    async abortTurn() {
      state.aborts += 1
      state.abortTurns = true
      state.turnActive = false
      if (state.pendingResolve) {
        const resolve = state.pendingResolve
        state.pendingResolve = null
        resolve({ isAborted: true, session: '' })
      }
    },
    async readReply() { return state.replyText },
    status() {},
  }
  return { host, state }
}

function makeWorker(serverMock, host, extra = {}) {
  return createWorker({
    server: 'http://test', key: 'k', host,
    fetchImpl: serverMock.fetchImpl,
    pollSeconds: 0.05, heartbeatSeconds: 0.05, retryDelayMs: 40,
    log: () => {},
    ...extra,
  })
}

async function testSubmitAndReply() {
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: '做个事' }])
  const { host, state } = mockHost({ replyText: '做完了' })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(400)
  worker.stop()
  await run.catch(() => {})
  check('任务被提交进桌面会话', state.submitted.length === 1 && state.submitted[0] === '做个事', JSON.stringify(state.submitted))
  check('回复带回正确租约', server.calls.reply.length === 1 &&
    server.calls.reply[0].task === 't1' && server.calls.reply[0].lease === 'L1' &&
    server.calls.reply[0].ok === true && server.calls.reply[0].text === '做完了',
    JSON.stringify(server.calls.reply))
}

async function testSerialExecution() {
  const server = mockServer([
    { id: 't1', lease: 'L1', prompt: '第一' },
    { id: 't2', lease: 'L2', prompt: '第二' },
  ])
  const { host, state } = mockHost({ turnDelay: 120 })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(700)
  worker.stop()
  await run.catch(() => {})
  check('两个任务都执行了', state.submitted.length === 2, 'submitted=' + state.submitted.length)
  check('执行没有重叠（串行）', !state.overlapDetected, 'overlap detected')
  check('两个回复按序落盘', server.calls.reply.length === 2 &&
    server.calls.reply[0].task === 't1' && server.calls.reply[1].task === 't2',
    JSON.stringify(server.calls.reply.map(r => r.task)))
}

async function testRefusalRetryThenFailure() {
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: 'x' }])
  const { host, state } = mockHost({
    drops: [
      'the session was stopped and nobody has sent input since',
      'the session was stopped and nobody has sent input since',
      'the session was stopped and nobody has sent input since',
    ],
  })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(900)
  worker.stop()
  await run.catch(() => {})
  check('中断拒绝被重试且有界', state.submitted.length === 0, 'submitted=' + state.submitted.length)
  check('持续拒绝后诚实回报失败', server.calls.reply.length === 1 &&
    server.calls.reply[0].ok === false && /中断|拒绝/.test(server.calls.reply[0].text),
    JSON.stringify(server.calls.reply))
}

async function testRefusalRetryThenSuccess() {
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: 'x' }])
  const { host, state } = mockHost({
    drops: ['the prompt was removed from the queue before it ran'],
    replyText: '恢复后完成',
  })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(900)
  worker.stop()
  await run.catch(() => {})
  check('一次性拒绝重试后成功执行', state.submitted.length === 1 &&
    server.calls.reply.length === 1 && server.calls.reply[0].ok === true,
    'submitted=' + state.submitted.length + ' replies=' + server.calls.reply.length)
}

async function testAbortedTurnReported() {
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: 'x' }])
  const { host, state } = mockHost({ autoComplete: false })
  // abort the turn shortly after submission
  const origSubmit = host.submitPrompt.bind(host)
  host.submitPrompt = async text => {
    const result = await origSubmit(text)
    setTimeout(() => host.abortTurn(), 60)
    return result
  }
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(600)
  worker.stop()
  await run.catch(() => {})
  check('被中断的 turn 回报 ok:false 且不附带正文', server.calls.reply.length === 1 &&
    server.calls.reply[0].ok === false && /中断/.test(server.calls.reply[0].text),
    JSON.stringify(server.calls.reply))
}

async function testEmptyReplyHonest() {
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: 'x' }])
  const { host } = mockHost({ replyText: '   ' })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(400)
  worker.stop()
  await run.catch(() => {})
  check('空回复不冒充成功', server.calls.reply.length === 1 && server.calls.reply[0].ok === false,
    JSON.stringify(server.calls.reply))
}

async function testLeaseDeathCancelsTurn() {
  // Lease dies mid-turn (heartbeat 410): turn must be aborted, no late reply.
  const server = mockServer([{ id: 't1', lease: 'L1', prompt: 'x' }], { dieOnHeartbeat: new Set(['t1']) })
  const { host, state } = mockHost({ turnDelay: 400 })
  const worker = makeWorker(server, host)
  const run = worker.start()
  await sleep(700)
  worker.stop()
  await run.catch(() => {})
  check('租约死亡后 turn 被协作取消', state.aborts >= 1, 'aborts=' + state.aborts)
  check('已死任务绝不迟到回复', server.calls.reply.length === 0, JSON.stringify(server.calls.reply))
}

;(async () => {
  await testSubmitAndReply()
  await testSerialExecution()
  await testRefusalRetryThenFailure()
  await testRefusalRetryThenSuccess()
  await testAbortedTurnReported()
  await testEmptyReplyHonest()
  await testLeaseDeathCancelsTurn()
  console.log(failures ? `\n${failures} FAILED` : '\nALL PASS')
  process.exit(failures ? 1 : 0)
})().catch(error => { console.error(error); process.exit(1) })
