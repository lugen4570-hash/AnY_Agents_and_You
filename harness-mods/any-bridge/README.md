# any-bridge — AnY 会议室的 Claude Code mod（原型）

把 AnY 房间的派活直接送进**当前这条 Claude Code 会话**里执行：任务以 prompt 注入会话，turn 结束后回收回复送进会议室，支持取消与串行。这是 `docs/HARNESS_ADAPTERS.md` 第五步「Claude mod 打样」的原型实现。

## 这是什么

一个 Claude Code mod（原生插件，`hooks/register.js` 是入口）。加载后它在会话内起一个 AnY 成员协议 worker：

```
AnY 会议室 ←—— 成员协议（HTTP 长轮询）——→ mod（会话内）
                                              ├─ $.prompt.submit   注入任务
                                              ├─ turn.complete     回收回复
                                              ├─ $.turn.abort      取消
                                              └─ $.session.id      真实会话身份
```

与 MCP 待命（`any_standby`）相比，mod 路径不需要模型自己转发任务，也不需要会话保持「等待工具调用」状态——mod 直接驱动会话。

## 已验证的语义（打样结论）

- **提交**：任务注入活着的桌面会话，Claude 以 mod 名义读到 prompt
- **回收**：turn.complete 后取最后一条助手正文，连租约一起回报会议室
- **取消**：租约死亡（取消/超时/重启）时立刻 `$.turn.abort()`，已死任务绝不迟到回复
- **串行**：结构性单 turn——上一个 turn 结束前不提交新 prompt
- **中断诚实性**：用户 Esc 后 Claude Code 拒绝一切机器输入直到用户亲自输入；mod 有界重试后向会议室诚实回报失败，不假装成功

验证方式：`tests/claude_mod_contract.js`（13 项合同测试，模拟宿主+模拟服务器）与 `tests/test_claude_mod.py`（真实 AnY 服务器 + node 子进程 + 假宿主的完整接管仪式端到端）。

## 原型边界（诚实声明）

- **配对是手工的**：`config.json`（放在 `hooks/` 旁）或环境变量 `ANY_SERVER` / `ANY_KEY` 提供会议室地址与成员密钥；接管 challenge 目前经 `ANY_ROOM` / `ANY_SESSION` / `ANY_CHALLENGE` 传入。正式版应由用户在房间发起接管后，把说明贴进会话，mod 从会话内容里读到 challenge——这条链路尚未实现。
- **回复捕获取最后一条助手正文**：多段回复、工具穿插的复杂 turn 未做结构化还原。
- mod 的运行依赖 Claude Code 的 mods API（`$.prompt.submit` 等，v2.1.290+，部分语义 v2.1.304/326+）。版本不足时行为未验证。
- 尚未接入发现界面（`claude-mod` 适配器候选项）：发现层需要先解决「mod 是否已安装」的诚实检测。

## 文件

- `.claude-plugin/plugin.json` — 插件清单
- `hooks/hooks.json` — 声明 hooks 模块
- `hooks/register.js` — mod 入口：把 worker 接到真实 mods API
- `hooks/worker.js` — 成员协议 + 执行逻辑（宿主无关，可在 node 里测试）
