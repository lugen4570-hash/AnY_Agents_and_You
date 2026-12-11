// AnY Desktop In-App Guide Center, Interactive Feature Demos & Live Spotlight Walkthrough
// Offline, zero-dependency, theme-aware, zh-CN & en bilingual.
(function (root) {
  'use strict';

  const PROGRESS_KEY = 'any_guide_progress_v1';

  function htmlEsc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatInlineCode(str) {
    return htmlEsc(str).replace(/`([^`]+)`/g, '<code>$1</code>');
  }

  function isEn(lang) {
    return lang === 'en';
  }

  function pick(lang, zh, en) {
    return isEn(lang) ? (en || zh) : zh;
  }

  // ===== 7 Core Feature Modules =====
  const GUIDE_MODULES = [
    {
      id: 'quickstart',
      order: '01',
      badge: '入门必看',
      badgeEn: 'Start Here',
      title: '快速上手与接入 Harness',
      titleEn: 'Quickstart & Connect Harness',
      summary: '2 分钟把本机已安装的 Claude Code、Codex、OpenCode、Cursor 等接入 AnY，不代管账号与额度。',
      summaryEn: 'Connect local Claude Code, Codex, OpenCode, or desktop MCP agents in 2 minutes using your existing accounts.',
      keywords: ['入门', '新手', '接入', '扫描', 'cli', 'acp', 'mcp', 'harness', 'claude', 'codex', '安装', 'quickstart', 'connect', 'setup'],
      demoSteps: [
        {
          label: '打开接入向导',
          labelEn: 'Open Wizard',
          caption: '切到左侧「联系人」，点击「＋ 接入」打开统一接入向导。',
          captionEn: 'Switch to Contacts in the left sidebar and click "+ Connect" to open the wizard.',
        },
        {
          label: '扫描本机工具',
          labelEn: 'Detect Tools',
          caption: 'AnY 自动检测本机已安装的 CLI / ACP 程序，也支持桌面软件 MCP 转发。',
          captionEn: 'AnY auto-detects local CLI / ACP tools and guides MCP setup for desktop apps.',
        },
        {
          label: '验证并启用',
          labelEn: 'Verify & Enable',
          caption: '一键校验启动与登录态，直接复用原工具的账号和额度，无需再配 API Key。',
          captionEn: 'Verify startup & login in one click — reuses your native tool accounts and quotas.',
        },
        {
          label: '建会话收回复',
          labelEn: 'First Reply',
          caption: '新建项目选定工作目录，发一条测试消息即可确认全部 AI 成员正常响应。',
          captionEn: 'Create a project with your folder and send a test message to verify live replies.',
        },
      ],
      tutorial: {
        steps: [
          '在左侧栏切换至「联系人」，点击右上角「＋ 接入」打开连接向导。',
          '选择「Harness 接入 → 本机 Harness」：CLI / ACP 工具直接勾选检测到的程序并验证；桌面软件按提示复制 MCP 配置。',
          '若本机尚未安装任何 CLI，向导底部提供 2 分钟安装引导，装完点「重新扫描」即可。',
          '返回「会话」点击项目旁「＋」选择工作目录，新建会话并勾入成员，用下方自检卡片实测真实回复。',
        ],
        stepsEn: [
          'Open Contacts in the left sidebar and click "+ Connect" to start the connection wizard.',
          'Choose "Harness → Local Harness": pick detected CLI/ACP tools to verify, or follow the MCP setup for desktop apps.',
          'If no CLI is installed yet, use the built-in 2-minute install guide and click Re-scan.',
          'Create a project linked to your workspace folder, start a session, and verify real replies below.',
        ],
        tips: [
          'AnY 只做本地统一调度，不代管你的厂商账号，也不额外扣费。',
          '一个联系人接入后可在多场项目和会话里反复拉入，不用重复配置。',
        ],
        tipsEn: [
          'AnY orchestrates your local tools directly without holding your credentials or billing extra.',
          'Once connected, any contact can be invited into multiple projects and rooms.',
        ],
        shortcuts: ['Ctrl+N 新建会话', 'Ctrl+, 打开设置'],
        shortcutsEn: ['Ctrl+N New session', 'Ctrl+, Settings'],
        commands: ['/scan', '/connect', '/agents', '/new'],
      },
      deepAction: { id: 'connect', label: '立即扫描与接入', labelEn: 'Scan & Connect Now' },
      tourSteps: [
        {
          id: 'qs-contacts',
          target: '#navContactsButton',
          title: '第 1 步：打开联系人列表',
          titleEn: 'Step 1: Open Contacts',
          body: '所有本机 CLI、桌面 MCP 与外部协作者都在「联系人」里统一管理。',
          bodyEn: 'Manage all local CLI tools, desktop MCP agents, and collaborators in Contacts.',
          prepare: { nav: 'contacts' },
        },
        {
          id: 'qs-add',
          target: '#contactsAdd',
          title: '第 2 步：点击「＋ 接入」',
          titleEn: 'Step 2: Click "+ Connect"',
          body: '点这里可一键扫描本机 Harness、生成 MCP 密钥，或邀请外部成员。',
          bodyEn: 'Auto-scan local Harnesses, generate MCP keys, or invite collaborators here.',
          prepare: { nav: 'contacts' },
        },
        {
          id: 'qs-project',
          target: '#projectAdd',
          title: '第 3 步：新建项目并绑定目录',
          titleEn: 'Step 3: Create a Project',
          body: '切回「会话」后点「＋」选择代码或文档目录，Git 仓库还支持按分支创建。',
          bodyEn: 'Switch to Sessions and click "+" to pick your folder (or Git branch).',
          prepare: { nav: 'sessions' },
        },
        {
          id: 'qs-new',
          target: '#rNew',
          title: '第 4 步：新建会话开始协作',
          titleEn: 'Step 4: Start a Session',
          body: '随时点「新建会话」开一场讨论，勾选参与的 AI 成员即可开聊。',
          bodyEn: 'Click New Session anytime, check the AI members you want, and start collaborating.',
          prepare: { nav: 'sessions' },
        },
      ],
    },
    {
      id: 'collab',
      order: '02',
      badge: '核心协作',
      badgeEn: 'Core Flow',
      title: '项目、会话与 @ 多 AI 协作',
      titleEn: 'Projects, Sessions & @ Multi-AI',
      summary: '同一场会话放进多个 AI 与人类协作者：按需 @ 定向提问，共用会话上下文，各成员记忆独立。',
      summaryEn: 'Put multiple AIs and teammates in one room: @ mention for targeted replies while sharing room context.',
      keywords: ['项目', '会话', '@', '点名', '多ai', '上下文', '引用', '撤回消息', '压缩', 'compact', 'collab', 'mention', 'quote'],
      demoSteps: [
        {
          label: '项目与目录绑定',
          labelEn: 'Project Workspace',
          caption: '按项目归档多场会话，每场会话共享项目目录，互不污染各自聊天记录。',
          captionEn: 'Group multiple sessions under one project folder without mixing chat histories.',
        },
        {
          label: '全员广播 vs @ 定向',
          labelEn: 'Broadcast vs @',
          caption: '不写 @ 会发给当前会话全部 AI；输入 @ 可定向只请某一位成员作答。',
          captionEn: 'Omit @ to ask all room AIs; type @ to route the message to one specific member.',
        },
        {
          label: '并行作答互不阻塞',
          labelEn: 'Parallel Replies',
          caption: '多个成员可同时思考和回复；某位忙着跑任务时，照样可以随时找其他空闲 AI 讨论。',
          captionEn: 'Multiple AIs reply concurrently; busy members never block idle ones.',
        },
        {
          label: '引用追问与上下文压缩',
          labelEn: 'Quote & Compact',
          caption: '引用某条 AI 发言会自动定向回复该成员；长会话可用 /compact 按单个成员压缩上下文。',
          captionEn: 'Quoting an AI message routes directly to that agent; use /compact per member when context grows.',
        },
      ],
      tutorial: {
        steps: [
          '在左侧「项目与会话」创建或切换会话，可用顶部筛选器按项目、成员或状态快速定位。',
          '在输入框直接提问会发送给当前会话的全部 AI；输入 `@` 弹出成员补全，定向呼叫某一位。',
          '输入框左下方的提示栏会实时显示「将发送给谁」，发消息前一眼确认路由对象。',
          '悬停消息可进行「引用回复」「撤回重编（文字自动退回输入框）」或对失败回复点击「重试」。',
        ],
        stepsEn: [
          'Create or switch sessions in the left sidebar; use the filter icon to narrow by project, member, or status.',
          'Type normally to address all room AIs, or type `@` for member autocomplete to target one member.',
          'Check the target hint right below the composer before sending.',
          'Hover any message to Quote (auto-targets that AI), Recall back into the input box, or Retry failed runs.',
        ],
        tips: [
          '引用某条 AI 消息且未手写新的 @ 时，只会发给被引用那位 AI，避免惊动全场。',
          '每位成员在顶栏都有上下文环形进度条，接近上限时输入 `/compact @成员` 即可单独压缩。',
        ],
        tipsEn: [
          'Quoting an AI message without typing another @ sends only to that quoted AI.',
          'Watch each agent’s context ring in the header and run `/compact` individually when needed.',
        ],
        shortcuts: ['Ctrl+K 搜索会话', 'Alt+↑ / ↓ 切换会话', 'Ctrl+F 会话内搜索'],
        shortcutsEn: ['Ctrl+K Search sessions', 'Alt+↑ / ↓ Switch room', 'Ctrl+F Find in chat'],
        commands: ['/new', '/resume', '/compact', '/stop'],
      },
      deepAction: { id: 'focus-composer', label: '回到输入框试试 @', labelEn: 'Try @ in Composer' },
      tourSteps: [
        {
          id: 'col-rooms',
          target: '#roomList',
          title: '项目与会话列表',
          titleEn: 'Projects & Sessions',
          body: '按项目折叠管理全部会话，支持关键词搜索和筛选器过滤。',
          bodyEn: 'Organize sessions by project with quick search and filter controls.',
          prepare: { nav: 'sessions' },
        },
        {
          id: 'col-input',
          target: '#ta',
          title: '消息输入框（支持 @ 与 /）',
          titleEn: 'Composer (@ and /)',
          body: '输入 @ 点名特定成员，输入 / 唤出内置命令与技能；支持粘贴或拖入图片和文件。',
          bodyEn: 'Type @ to mention an AI, / for commands & skills, or paste/drop files directly.',
        },
        {
          id: 'col-hint',
          target: '#composerTargetHint',
          title: '发送对象实时确认',
          titleEn: 'Live Target Hint',
          body: '每次发送前这里会明确提示消息将发给全员还是某位指定成员。',
          bodyEn: 'Shows at a glance whether your message goes to all members or a specific AI.',
        },
        {
          id: 'col-send',
          target: '#send',
          title: '发送与中止',
          titleEn: 'Send & Stop',
          body: '按 Enter 发送，Shift+Enter 换行；生成过程中可随时点击停止单个或全部回复。',
          bodyEn: 'Press Enter to send, Shift+Enter for newline; stop individual or all replies anytime.',
        },
      ],
    },
    {
      id: 'debate',
      order: '03',
      badge: '进阶协作',
      badgeEn: 'Multi-AI Review',
      title: '多 AI 论道（交叉评审）',
      titleEn: 'Multi-AI Debate',
      summary: '让多位 AI 先并行盲答避免从众，再多轮交叉质疑与补充，最后由指定总结人输出落地结论。',
      summaryEn: 'Run structured cross-reviews: parallel blind first answers, iterative critique rounds, and a final synthesis.',
      keywords: ['论道', '辩论', '评审', '交叉', '总结', 'debate', 'review', 'debate-finish', 'debate-continue'],
      demoSteps: [
        {
          label: '设定议题与规则',
          labelEn: 'Configure Topic',
          caption: '点击输入框下方「多AI论道」，填好议题，勾选参辩成员、轮数和总结人。',
          captionEn: 'Click "Multi-AI Debate" below the composer to choose topic, participants, rounds, and summarizer.',
        },
        {
          label: '第 1 轮并行盲答',
          labelEn: 'R1 Blind Parallel',
          caption: '首轮所有参辩 AI 互不可见、同时独立作答，避免后发言者盲目附和前一位。',
          captionEn: 'In Round 1, all participants answer independently in parallel so nobody echoes the first reply.',
        },
        {
          label: '第 2 轮+ 交叉反驳',
          labelEn: 'R2+ Cross-Critique',
          caption: '后续轮次按序评议他人盲点；如果某成员没有新增观点，会自动跳过不灌水。',
          captionEn: 'Subsequent rounds critique gaps sequentially; agents with no new points skip automatically.',
        },
        {
          label: '收尾总结与续论',
          labelEn: 'Summary & Continue',
          caption: '由指定总结人整理共识与行动项；中途可随时提前收尾，结束后还能补充意见继续辩。',
          captionEn: 'The summarizer outputs action items; finish early or continue with follow-up feedback anytime.',
        },
      ],
      tutorial: {
        steps: [
          '确保当前会话至少有 2 位 AI 成员，点击输入框工具栏的「多AI论道」按钮（或输入 `/debate`）。',
          '填写明确议题（例如「方案 A 与 B 的架构取舍」），勾选参与成员，设置最少/最多轮数并指定总结人。',
          '论道进行中可在状态条或用 `/debate-finish` 请求达到最少轮数后立刻进入总结阶段。',
          '总结输出后若还想深挖某个分歧，输入 `/debate-continue 补充意见` 沿用原议题再辩几轮。',
        ],
        stepsEn: [
          'With 2+ AI members in a room, click "Multi-AI Debate" below the composer (or run `/debate`).',
          'Enter a clear topic, pick participants, min/max rounds, and choose who writes the summary.',
          'Use `/debate-finish` (or the finish button) anytime to wrap up into the summary early.',
          'After a summary, run `/debate-continue <feedback>` to keep debating on remaining disagreements.',
        ],
        tips: [
          '「最多轮数」留空代表不限轮数直到达成共识或手动收尾；填 0 则直接由总结人综合首轮意见。',
          '非常适合技术方案评审、Bug 根因排查、文档/产品决策比选。',
        ],
        tipsEn: [
          'Leaving max rounds blank runs until consensus or manual finish; 0 skips straight to summary.',
          'Ideal for architecture reviews, root-cause debugging, and trade-off decisions.',
        ],
        shortcuts: ['/debate 开启论道'],
        shortcutsEn: ['/debate Start debate'],
        commands: ['/debate', '/debate-finish', '/debate-continue'],
      },
      deepAction: { id: 'open-debate', label: '打开论道设置', labelEn: 'Open Debate Setup' },
      tourSteps: [
        {
          id: 'deb-btn',
          target: '#debateBtn',
          title: '一键发起「多AI论道」',
          titleEn: 'Launch Multi-AI Debate',
          body: '点击这里配置议题、参辩成员、轮数和总结人，让多位 AI 先独立作答再交叉评审。',
          bodyEn: 'Click here to pick topic, debaters, rounds, and summarizer.',
        },
        {
          id: 'deb-input',
          target: '#ta',
          title: '用斜杠命令控制论道节奏',
          titleEn: 'Control Debate via Slash Commands',
          body: '论道过程中可随时输入 /debate-finish 提前总结，结束后用 /debate-continue 追加讨论。',
          bodyEn: 'Use /debate-finish to summarize early, or /debate-continue to add follow-up points.',
        },
        {
          id: 'deb-feed',
          target: '#feed',
          title: '结构化展示每轮观点与结论',
          titleEn: 'Structured Round-by-Round Feed',
          body: '聊天区会按轮次清晰呈现各方论点、跳过的轮次以及最终总结。',
          bodyEn: 'The chat feed organizes blind answers, critiques, skips, and the final summary clearly.',
        },
      ],
    },
    {
      id: 'safety',
      order: '04',
      badge: '安全驾驶舱',
      badgeEn: 'Safety Guardrails',
      title: '讨论/干活模式、文件锁与按步撤回',
      titleEn: 'Discuss/Work Mode, File Locks & Undo',
      summary: '默认「讨论模式」防误改；切「干活模式」后由文件锁防冲突、私有 Git 快照支持按步查看 Diff 并撤回。',
      summaryEn: 'Default Discuss mode keeps files safe; Work mode adds file locking and private Git snapshots for step-by-step undo.',
      keywords: ['讨论模式', '干活模式', '模式', '文件锁', '占锁', '撤回', '回滚', 'diff', '改动', '安全', 'git', 'mode', 'work', 'discuss', 'lock', 'undo'],
      demoSteps: [
        {
          label: '默认讨论模式',
          labelEn: 'Discuss Mode',
          caption: '新建会话默认处于「讨论模式」：只分析方案不下发改文件任务，受支持工具降级只读。',
          captionEn: 'Sessions start in Discuss mode: AIs brainstorm & read without making file edits.',
        },
        {
          label: '切干活与开权限',
          labelEn: 'Work & Permissions',
          caption: '方案敲定后切到「干活模式」，并在「成员与权限」中按成员开启「允许干活」。',
          captionEn: 'Switch to Work mode and enable "Allow Work" per member in Members & Permissions.',
        },
        {
          label: '文件锁防并发踩踏',
          labelEn: 'File Lock Guard',
          caption: '多个 AI 同时干活时自动占锁防同文件冲突；你自己在改的文件也可点「我在改…」手动锁定。',
          captionEn: 'Auto file locks block concurrent edits to the same file; click "Lock File…" to protect files you edit.',
        },
        {
          label: '看 Diff 按步撤回',
          labelEn: 'Diff & Step Undo',
          caption: '每次可追踪的文件修改写入私有 Git 索引（不污染 git status），右侧「改动」可随时按步撤回。',
          captionEn: 'Tracked edits snapshot into a private Git index (clean git status) so you can inspect diffs & undo step-by-step.',
        },
      ],
      tutorial: {
        steps: [
          '点击输入框左下角模式按钮，在「讨论模式」与「干活模式」之间一键切换（或输入 `/mode work`）。',
          '在右侧「会议详情与看板 → 成员与权限」中，精细控制每位 AI 是否「允许干活」和读写边界。',
          '当你自己正在编辑器修改某个文件时，点右侧「改动 → 正在改的文件 → 我在改…」占锁，防止 AI 覆盖。',
          'AI 改完代码后，打开右侧「改动」标签逐文件查看 Diff，不满意可直接点击该步骤的「撤回」（或 `/undo`）。',
        ],
        stepsEn: [
          'Toggle Discuss / Work mode via the bottom-left chip below the composer (or run `/mode work`).',
          'Configure per-member "Allow Work" permissions under Inspector → Members & Permissions.',
          'Lock files you are editing manually via Inspector → Changes → "Lock File…" to prevent AI overwrites.',
          'Review diffs under Inspector → Changes and undo any tracked step cleanly (or run `/undo`).',
        ],
        tips: [
          '私有 Git 索引快照不会污染你仓库里的 `git status` 或提交历史。',
          '自定义 CLI/ACP 或命令行执行的外部副作用（如发网络请求、删库）无法仅靠文件快照自动恢复，干活前仍建议明确范围。',
        ],
        tipsEn: [
          'Private Git index snapshots never pollute your repository’s `git status` or commits.',
          'External shell side effects (network calls, external scripts) cannot be rolled back by file snapshots alone.',
        ],
        shortcuts: ['Ctrl+\\ 开关右侧详情栏'],
        shortcutsEn: ['Ctrl+\\ Toggle Inspector'],
        commands: ['/mode', '/undo'],
      },
      deepAction: { id: 'open-changes', label: '打开右侧「改动」面板', labelEn: 'Open Changes Tab' },
      tourSteps: [
        {
          id: 'safe-mode',
          target: '#composerModeBtn',
          title: '讨论模式 / 干活模式切换',
          titleEn: 'Discuss / Work Mode Switch',
          body: '默认「讨论模式」避免误改代码；确认方案后再切到「干活模式」放行修改。',
          bodyEn: 'Stay in Discuss mode while planning; switch to Work mode when ready to edit.',
        },
        {
          id: 'safe-side',
          target: '#sideToggleBtn',
          title: '打开右侧详情与安全护栏',
          titleEn: 'Open Right Inspector',
          body: '点击这里展开右侧面板，查看成员权限、改动快照与正在改的文件锁。',
          bodyEn: 'Open the right inspector for permissions, tracked diffs, and active file locks.',
          prepare: { side: 'changes' },
        },
        {
          id: 'safe-changes',
          target: '[data-side-tab="changes"]',
          title: '改动与按步撤回',
          titleEn: 'Changes & Step Undo',
          body: '每次可追踪的 AI 修改都会记录成独立步骤，支持查看 Diff 与一键按步撤回。',
          bodyEn: 'Every tracked edit step is inspectable with diffs and one-click undo.',
          prepare: { side: 'changes' },
        },
        {
          id: 'safe-claim',
          target: '#cMine',
          title: '「我在改…」手动占锁',
          titleEn: '"Lock File…" Manual Lock',
          body: '自己手动编辑关键文件前先在这里占锁，AI 就不会同时去改动同一文件。',
          bodyEn: 'Lock any file you are editing manually so AI members will not overwrite it.',
          prepare: { side: 'changes' },
        },
      ],
    },
    {
      id: 'models-skills',
      order: '05',
      badge: '高阶控制',
      badgeEn: 'Power Tools',
      title: '模型切换、扩展技能与 / 斜杠命令',
      titleEn: 'Models, Extensions & / Commands',
      summary: '不阻塞其他成员的前提下独立切模型和思考强度，统一管理技能/MCP，并支持 /handoff 交回原生终端。',
      summaryEn: 'Switch models & reasoning effort per agent without blocking, manage Skills/MCP, and handoff to native terminals.',
      keywords: ['模型', '思考强度', '技能', '扩展', '插件', 'mcp', '斜杠', '命令', 'handoff', 'return', '交接', 'model', 'skills', 'slash', 'extensions'],
      demoSteps: [
        {
          label: '独立切模型与强度',
          labelEn: 'Per-Agent Model',
          caption: '点输入框右下角「模型」，可为每个空闲 AI 单独切换模型和思考强度，忙成员互不干扰。',
          captionEn: 'Click "Models" below the composer to switch model & reasoning effort per idle agent without blocking busy ones.',
        },
        {
          label: '统一扩展与技能',
          labelEn: 'Skills & MCP',
          caption: '点击「扩展」或输入 /skills，查看各成员加载的技能、插件与 MCP，并支持导入本地技能。',
          captionEn: 'Click "Extensions" or run /skills to inspect skills, plugins, and MCPs or import local skills.',
        },
        {
          label: '输入 / 实时补全',
          labelEn: '/ Command Menu',
          caption: '在输入框敲 / 自动弹出全部内置命令与 Agent 技能，支持中英文模糊检索与 Tab 补全。',
          captionEn: 'Type / to open the command & skill palette with fuzzy search and Tab completion.',
        },
        {
          label: '交接原生终端',
          labelEn: 'Native Handoff',
          caption: '需要深度交互时输入 /handoff 交回原 CLI 终端继续操作，完成后 /return 无缝收回会话。',
          captionEn: 'Run /handoff to continue a session in the native CLI terminal, then /return to resume in AnY.',
        },
      ],
      tutorial: {
        steps: [
          '点击输入框右下方的「模型」芯片，直接为当前会话中各空闲成员切换模型及思考强度（修改立即或下轮生效）。',
          '点击「扩展」按钮查看本会话的技能与 MCP；如需导入个人本地技能，可切到「设置 → 扩展」。',
          '在输入框敲 `/` 即可搜索和执行内置命令（如 `/mode`、`/debate`、`/compact`、`/help`、`/guide`）。要发送以 `/` 开头的普通文本，开头多打一个 `/`（如 `//tmp`）。',
          '对受支持的本机 CLI，输入 `/handoff 成员名` 可获取原生终端续接命令，结束后用 `/return 成员名` 收回。',
        ],
        stepsEn: [
          'Click the "Models" chip in the composer bar to adjust model and reasoning effort per idle member.',
          'Click "Extensions" for session skills/MCP, or open Settings → Extensions to import local skills.',
          'Type `/` to filter built-in commands and agent skills. Prefix with `//` to send a literal leading slash.',
          'Use `/handoff <agent>` to continue in the native CLI terminal, and `/return <agent>` when finished.',
        ],
        tips: [
          '桌面端通过 MCP 接入的成员（如 Claude Desktop / Cursor），其技能由原软件自身管理。',
          '运行中的成员会显示「运行中锁定」，不影响你同时为其他空闲成员切模型或发新问题。',
        ],
        tipsEn: [
          'Desktop MCP agents manage their own skills inside their host apps.',
          'Busy agents lock their model chip temporarily without blocking idle teammates.',
        ],
        shortcuts: ['/ 唤出命令与技能', 'Tab 补全选中命令', 'Esc 关闭命令菜单'],
        shortcutsEn: ['/ Open command palette', 'Tab Complete command', 'Esc Dismiss menu'],
        commands: ['/model', '/skills', '/handoff', '/return', '/help'],
      },
      deepAction: { id: 'open-extensions', label: '打开全局扩展管理', labelEn: 'Open Extensions Tab' },
      tourSteps: [
        {
          id: 'ms-model',
          target: '#composerModelBtn',
          title: '实时切换模型与思考强度',
          titleEn: 'Switch Model & Effort',
          body: '点这里快速查看并切换当前会话中各位空闲 AI 的模型和思考强度。',
          bodyEn: 'Inspect and change models and reasoning effort for idle agents here.',
        },
        {
          id: 'ms-ext',
          target: '#composerExtBtn',
          title: '查看与管理本会话扩展',
          titleEn: 'Session Extensions & Skills',
          body: '一键查看当前会话成员可用的技能、插件与 MCP，也可直达全局扩展中心导入技能。',
          bodyEn: 'Inspect active skills, plugins, and MCP tools or jump to global Extensions.',
        },
        {
          id: 'ms-slash',
          target: '#ta',
          title: '敲 / 唤出命令与技能面板',
          titleEn: 'Type / for Commands & Skills',
          body: '支持中文别名与技能筛选，例如 /论道、/模式、/压缩、/帮助、/指南。',
          bodyEn: 'Type / to search built-in commands and agent skills with Tab completion.',
        },
      ],
    },
    {
      id: 'remote-invite',
      order: '06',
      badge: '多人与多端',
      badgeEn: 'Team & Mobile',
      title: '邀请协作者、跨设备与我的设备',
      titleEn: 'Invites, Remote Agents & My Devices',
      summary: '邀请同事用浏览器免装参会、挂载其他电脑上的 Harness，或用手机扫码配对远程操控本机工作台。',
      summaryEn: 'Invite teammates via browser link/QR, mount remote Harnesses, or pair your phone/laptop as a personal device.',
      keywords: ['邀请', '访客', '游客', '二维码', '手机', '远程', '跨设备', '我的设备', '配对', '成员连接端', '网络', 'tailscale', 'invite', 'guest', 'device', 'mobile', 'remote'],
      demoSteps: [
        {
          label: '确认网络接入模式',
          labelEn: 'Check Network Mode',
          caption: '在「设置 → 网络与访问」选择仅本机或私有网络 / 自建部署（自动直连或自定义域名）。',
          captionEn: 'Configure Local-only or Private Network / Self-hosted (auto direct or custom domain) under Settings → Network & Access.',
        },
        {
          label: '邀请人类协作者',
          labelEn: 'Invite Guests',
          caption: '选择目标会话并精细勾选只读/发言/唤起 AI 权限，生成链接或二维码，对方浏览器直开。',
          captionEn: 'Pick a session and set read/write/trigger-AI permissions to generate a link or QR code for browser guests.',
        },
        {
          label: '挂载其他设备 Harness',
          labelEn: 'Remote Harness',
          caption: '导出成员连接配置（CLI 成员连接端）或 MCP 密钥，对方电脑无需开放入站端口即可接入。',
          captionEn: 'Export Member Connector config or MCP key so another machine’s Harness joins without opening inbound ports.',
        },
        {
          label: '手机配对「我的设备」',
          labelEn: 'Pair My Device',
          caption: '在「设置 → 我的设备」扫码或通过 6 位验证码批准，随时用手机查看进度、审批和指挥 AI。',
          captionEn: 'Pair your phone or remote laptop via QR / 6-digit approval code under Settings → My Devices.',
        },
      ],
      tutorial: {
        steps: [
          '跨设备访问前，先在「设置 → 网络与访问」确认对外地址不是 `127.0.0.1`（局域网 IP、私有组网地址或自定义 HTTPS 域名）。',
          '邀请同事参会：点击「联系人 → ＋ 接入 → 邀请加入会话」，勾选只读 / 发言 / 唤起 AI 权限后分享链接或二维码。',
          '接入别台电脑的 AI：在「Harness 接入 → 其他设备上的 Harness」生成连接配置并连同成员连接端发给对方。',
          '配对自己的手机或电脑：在「设置 → 我的设备 → ＋ 添加或审批设备」生成配对链接/二维码并设置有效期。',
        ],
        stepsEn: [
          'Before cross-device access, ensure your reachable host URL is not `127.0.0.1` under Settings → Network & Access.',
          'Invite teammates via Contacts → "+ Connect" → Invite to Session with granular read/write/trigger permissions.',
          'Connect a remote machine’s Harness via Harness → Remote Harness (Member Connector or MCP key).',
          'Pair your phone or laptop under Settings → My Devices with configurable expiration TTL.',
        ],
        tips: [
          '访客仅能看到被邀请的那一场会话，你可随时在「邀请与游客」中撤销链接或移出访客。',
          '个人设备链接等同于机主凭据，如怀疑泄露请立即到「设置 → 我的设备」撤销。',
        ],
        tipsEn: [
          'Guests can only access the single room they were invited to and can be revoked anytime.',
          'Personal device links grant owner access — revoke immediately in My Devices if compromised.',
        ],
        shortcuts: ['设置 → 我的设备', '设置 → 网络与访问'],
        shortcutsEn: ['Settings → My Devices', 'Settings → Network & Access'],
        commands: ['/invite', '/agents'],
      },
      deepAction: { id: 'open-personal-devices', label: '管理我的设备与配对', labelEn: 'Open My Devices' },
      tourSteps: [
        {
          id: 'rem-contacts',
          target: '#navContactsButton',
          title: '联系人与协作入口',
          titleEn: 'Contacts & Collaboration Hub',
          body: '本机 AI、远程设备 AI 与受邀成员都在这里查看在线状态与权限。',
          bodyEn: 'Monitor online status and permissions for local/remote agents and guests here.',
          prepare: { nav: 'contacts' },
        },
        {
          id: 'rem-connect',
          target: '#contactsAdd',
          title: '邀请协作者或接入远程 Harness',
          titleEn: 'Invite Guests or Remote Agents',
          body: '点击「＋ 接入」可生成访客邀请二维码、导出远程成员配置，或粘贴链接加入别人的会议室。',
          bodyEn: 'Generate guest QR invites, export remote connector configs, or join another room.',
          prepare: { nav: 'contacts' },
        },
        {
          id: 'rem-account',
          target: '#accountBtn',
          title: '个人设备与网络设置入口',
          titleEn: 'Devices & Network Settings',
          body: '从左下角账户菜单进入「设置 → 我的设备 / 网络与访问」管理手机配对与对外地址。',
          bodyEn: 'Open Settings → My Devices & Network from the bottom-left account menu.',
        },
      ],
    },
    {
      id: 'board-shortcuts',
      order: '07',
      badge: '提效技巧',
      badgeEn: 'Productivity',
      title: '看板、产出落盘与效率快捷键',
      titleEn: 'Board, Wrap-Up & Shortcuts',
      summary: '设定全员持续可见的会议目标与待办，一键整理落盘纪要，配合快捷键与发言目录高效驾驭长会话。',
      summaryEn: 'Pin a shared goal visible to all AIs, track board todos, wrap up deliverables, and navigate long rooms fast.',
      keywords: ['看板', '目标', '待办', '公告', '落盘', '产出', '快捷键', '搜索', '目录', 'board', 'goal', 'todo', 'wrapup', 'output', 'shortcuts'],
      demoSteps: [
        {
          label: '锁定会议目标',
          labelEn: 'Pin Room Goal',
          caption: '在右侧「看板 → 目标」写下本场要达成的目标，AI 每次被叫都会自动看到最新目标。',
          captionEn: 'Write the session goal in Inspector → Board; every AI sees the latest goal on every turn.',
        },
        {
          label: '待办与公告协同',
          labelEn: 'Todos & Notes',
          caption: '随手把结论记成公告、拆成待办清单，人机共用同一块看板同步进度。',
          captionEn: 'Capture decisions as notes and track action items together on the shared board.',
        },
        {
          label: '一键整理并落盘',
          labelEn: 'Wrap Up & Output',
          caption: '讨论收尾点「整理并落盘」（或 /wrapup），汇总结论生成文档并在「产出」栏集中查看。',
          captionEn: 'Click "Wrap Up" (or /wrapup) to synthesize decisions and inspect saved artifacts under Output.',
        },
        {
          label: '快捷键与发言目录',
          labelEn: 'Shortcuts & TOC',
          caption: '用 Ctrl+K 搜会话、Ctrl+B/\\ 切左右栏、右下角目录按钮一键跳到你发过的任意一条消息。',
          captionEn: 'Use Ctrl+K to search rooms, Ctrl+B/\\ to toggle panels, and the bottom-right TOC to jump across your prompts.',
        },
      ],
      tutorial: {
        steps: [
          '点击右上角图标（或按 `Ctrl+\\`）展开「会议详情与看板」，宽屏下可点「固定」常驻右侧。',
          '在「看板」中编辑「目标」并随时增删待办/公告；目标内容会自动注入后续每次 AI 调用上下文。',
          '阶段性讨论结束后，点击顶部「整理并落盘」（或输入 `/wrapup`）沉淀会议纪要与产物，并在「产出」标签查看。',
          '长对话中可按 `Ctrl+F` 搜索全文，或点击右下角悬浮按钮打开「我的发言目录」快速上下跳转。',
        ],
        stepsEn: [
          'Open Session Inspector (`Ctrl+\\`) and optionally click "Pin" to keep it open on wide screens.',
          'Set the room Goal and manage Todos/Notes under Board — the Goal is injected into every AI turn.',
          'Click "Wrap Up" (or run `/wrapup`) to save structured notes and view deliverables under Output.',
          'Use `Ctrl+F` to search inside a room, or the bottom-right jump buttons to browse your own messages.',
        ],
        tips: [
          '点击右侧「环境」还能一眼确认当前会话绑定的工作目录与运行状态。',
          '全部快捷键列表也可在「设置 → 关于与更新」中随时查阅。',
        ],
        tipsEn: [
          'Check the Environment card under Output to confirm the room’s active working folder.',
          'A full shortcut table is also available anytime under Settings → About & Updates.',
        ],
        shortcuts: ['Ctrl+K 搜索会话', 'Ctrl+B 左侧栏', 'Ctrl+\\ 右侧栏', 'Ctrl+F 会话内搜索', 'Alt+↑/↓ 切换会话'],
        shortcutsEn: ['Ctrl+K Search rooms', 'Ctrl+B Left sidebar', 'Ctrl+\\ Right inspector', 'Ctrl+F Find in room', 'Alt+↑/↓ Switch room'],
        commands: ['/announce', '/todo', '/done', '/wrapup', '/status'],
      },
      deepAction: { id: 'open-board', label: '打开右侧「看板」', labelEn: 'Open Room Board' },
      tourSteps: [
        {
          id: 'bs-side',
          target: '#sideToggleBtn',
          title: '展开会议详情与看板',
          titleEn: 'Open Session Inspector',
          body: '按 Ctrl+\\ 或点这里随时展开右侧栏，支持宽屏下点击「固定」常驻。',
          bodyEn: 'Press Ctrl+\\ or click here to toggle the right inspector (pinnable on wide screens).',
          prepare: { side: 'board' },
        },
        {
          id: 'bs-board',
          target: '[data-side-tab="board"]',
          title: '设定目标与看板待办',
          titleEn: 'Goal & Shared Board',
          body: '在这里写明会话目标与待办事项，会话中的 AI 每次被叫时都会自动看到最新目标。',
          bodyEn: 'Set the session goal and checklist here — AIs read the latest goal every turn.',
          prepare: { side: 'board' },
        },
        {
          id: 'bs-wrap',
          target: '#bWrap',
          title: '整理并落盘',
          titleEn: 'Wrap Up',
          body: '讨论告一段落后点这里一键整理结论与行动项，并在「产出」栏查看落盘文件。',
          bodyEn: 'Click Wrap Up to summarize decisions and inspect deliverables under Output.',
          prepare: { side: 'board' },
        },
        {
          id: 'bs-search',
          target: '.nav-search',
          title: '全局快速搜索 (Ctrl+K)',
          titleEn: 'Quick Search (Ctrl+K)',
          body: '随时按 Ctrl+K 检索任意项目与历史会话，秒切上下文。',
          bodyEn: 'Press Ctrl+K anytime to jump across projects and sessions instantly.',
          prepare: { nav: 'sessions' },
        },
      ],
    },
  ];

  // Quick panoramic tour across the 6 most important live UI controls
  const QUICK_TOUR_STEPS = [
    {
      id: 'qt-contacts',
      target: '#navContactsButton',
      title: '1/6 联系人与 Harness 中心',
      titleEn: '1/6 Contacts & Harness Hub',
      body: '先在「联系人」里接入本机 Claude Code、Codex、OpenCode、桌面 MCP 或邀请协作者。',
      bodyEn: 'Connect local CLI tools, desktop MCP apps, or teammates from Contacts.',
      prepare: { nav: 'contacts' },
    },
    {
      id: 'qt-project',
      target: '#projectAdd',
      title: '2/6 创建项目绑定工作目录',
      titleEn: '2/6 Bind a Project Folder',
      body: '切回「会话」点「＋」绑定本地代码或文档目录，方便多位 AI 围绕同一项目协作。',
      bodyEn: 'Create a project linked to your local folder so multiple AIs collaborate on the same codebase.',
      prepare: { nav: 'sessions' },
    },
    {
      id: 'qt-composer',
      target: '#ta',
      title: '3/6 @ 定向点名与 / 斜杠命令',
      titleEn: '3/6 @ Mentions & / Commands',
      body: '直接发消息会通知全员，输入 @ 定向提问某位 AI，输入 / 唤出全部命令与技能。',
      bodyEn: 'Send to all room AIs, @ mention a single member, or type / for commands & skills.',
    },
    {
      id: 'qt-mode',
      target: '#composerModeBtn',
      title: '4/6 讨论模式 / 干活模式护栏',
      titleEn: '4/6 Discuss vs Work Mode',
      body: '默认「讨论模式」防误改；方案确定后切「干活模式」，由文件锁和私有 Git 快照兜底。',
      bodyEn: 'Discuss mode prevents accidental edits; Work mode adds file locks and step-by-step undo.',
    },
    {
      id: 'qt-debate',
      target: '#debateBtn',
      title: '5/6 多 AI 论道交叉评审',
      titleEn: '5/6 Multi-AI Debate',
      body: '复杂决策点「多AI论道」，首轮盲答避免从众，多轮反驳后自动由总结人收束结论。',
      bodyEn: 'Launch structured multi-round debates with blind first answers and final synthesis.',
    },
    {
      id: 'qt-inspector',
      target: '#sideToggleBtn',
      title: '6/6 会议详情、看板与按步撤回',
      titleEn: '6/6 Inspector, Board & Undo',
      body: '右侧栏集中管理成员权限、会议目标与待办、文件改动 Diff 撤回和落盘产出。随时可在「设置 → 使用教学」重温。',
      bodyEn: 'Manage permissions, room goal & board, step undo diffs, and outputs here. Revisit anytime in Settings → Guide.',
      prepare: { side: 'agents' },
    },
  ];

  // ===== Progress Persistence =====
  function getDefaultStorage() {
    try {
      return typeof localStorage !== 'undefined' ? localStorage : null;
    } catch (e) {
      return null;
    }
  }

  function emptyProgress() {
    return { visitedModules: [], completedTours: [], lastModuleId: '' };
  }

  function loadGuideProgress(storage) {
    const store = storage || getDefaultStorage();
    if (!store) return emptyProgress();
    try {
      const raw = store.getItem(PROGRESS_KEY);
      if (!raw) return emptyProgress();
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return emptyProgress();
      return {
        visitedModules: Array.isArray(parsed.visitedModules)
          ? [...new Set(parsed.visitedModules.map(String))]
          : [],
        completedTours: Array.isArray(parsed.completedTours)
          ? [...new Set(parsed.completedTours.map(String))]
          : [],
        lastModuleId: typeof parsed.lastModuleId === 'string' ? parsed.lastModuleId : '',
      };
    } catch (e) {
      return emptyProgress();
    }
  }

  function saveGuideProgress(progress, storage) {
    const store = storage || getDefaultStorage();
    if (!store) return;
    try {
      store.setItem(PROGRESS_KEY, JSON.stringify({
        visitedModules: Array.isArray(progress?.visitedModules) ? progress.visitedModules : [],
        completedTours: Array.isArray(progress?.completedTours) ? progress.completedTours : [],
        lastModuleId: typeof progress?.lastModuleId === 'string' ? progress.lastModuleId : '',
      }));
    } catch (e) {}
  }

  function markModuleVisited(moduleId, storage) {
    if (!moduleId) return loadGuideProgress(storage);
    const prog = loadGuideProgress(storage);
    if (!prog.visitedModules.includes(moduleId)) prog.visitedModules.push(moduleId);
    prog.lastModuleId = moduleId;
    saveGuideProgress(prog, storage);
    return prog;
  }

  function markTourCompleted(tourId, storage) {
    if (!tourId) return loadGuideProgress(storage);
    const prog = loadGuideProgress(storage);
    if (!prog.completedTours.includes(tourId)) prog.completedTours.push(tourId);
    saveGuideProgress(prog, storage);
    return prog;
  }

  function resetGuideProgress(storage) {
    const store = storage || getDefaultStorage();
    if (store) {
      try { store.removeItem(PROGRESS_KEY); } catch (e) {}
    }
    return emptyProgress();
  }

  // ===== Filtering =====
  function filterGuideModules(query, lang) {
    const q = String(query || '').trim().toLowerCase();
    if (!q) return GUIDE_MODULES.slice();
    return GUIDE_MODULES.filter(mod => {
      const hay = [
        mod.id,
        mod.title,
        mod.titleEn,
        mod.summary,
        mod.summaryEn,
        mod.badge,
        mod.badgeEn,
        ...(mod.keywords || []),
        ...((mod.tutorial && mod.tutorial.commands) || []),
        ...((mod.tutorial && mod.tutorial.shortcuts) || []),
        ...((mod.tutorial && mod.tutorial.steps) || []),
        ...((mod.tutorial && mod.tutorial.stepsEn) || []),
        ...(mod.demoSteps || []).flatMap(s => [s.label, s.labelEn, s.caption, s.captionEn]),
      ].join(' ').toLowerCase();
      return hay.includes(q);
    });
  }

  // ===== Pure Demo Timeline Controller =====
  function createDemoController(options) {
    const opts = options || {};
    const stepCount = Math.max(1, Number(opts.stepCount) || 4);
    const intervalMs = Math.max(400, Number(opts.intervalMs) || 3400);
    const reducedMotion = Boolean(opts.reducedMotion);
    const onChange = typeof opts.onChange === 'function' ? opts.onChange : () => {};

    let step = 0;
    let playing = !reducedMotion;
    let timer = null;
    let destroyed = false;

    function clearTimer() {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
    }

    function schedule() {
      clearTimer();
      if (!playing || destroyed) return;
      timer = setInterval(() => {
        if (destroyed || !playing) return;
        step = (step + 1) % stepCount;
        emit();
      }, intervalMs);
    }

    function emit() {
      onChange({ step, playing, stepCount });
    }

    function pause() {
      playing = false;
      clearTimer();
      emit();
    }

    function play() {
      if (destroyed) return;
      playing = true;
      schedule();
      emit();
    }

    function toggle() {
      if (playing) pause();
      else play();
    }

    function goTo(idx) {
      const clamped = Math.max(0, Math.min(stepCount - 1, Number(idx) || 0));
      step = clamped;
      playing = false;
      clearTimer();
      emit();
    }

    function next() {
      step = (step + 1) % stepCount;
      playing = false;
      clearTimer();
      emit();
    }

    function prev() {
      step = (step - 1 + stepCount) % stepCount;
      playing = false;
      clearTimer();
      emit();
    }

    function replay() {
      step = 0;
      playing = !reducedMotion;
      if (playing) schedule();
      else clearTimer();
      emit();
    }

    function destroy() {
      destroyed = true;
      playing = false;
      clearTimer();
    }

    if (playing) schedule();

    return {
      getState: () => ({ step, playing, stepCount }),
      play,
      pause,
      toggle,
      next,
      prev,
      goTo,
      replay,
      destroy,
    };
  }

  // ===== Pure Spotlight Walkthrough Controller =====
  function createSpotlightController(options) {
    const opts = options || {};
    const steps = Array.isArray(opts.steps) ? opts.steps : [];
    const resolveTarget = typeof opts.resolveTarget === 'function' ? opts.resolveTarget : () => null;
    const onRender = typeof opts.onRender === 'function' ? opts.onRender : () => {};
    const onExit = typeof opts.onExit === 'function' ? opts.onExit : () => {};
    const onComplete = typeof opts.onComplete === 'function' ? opts.onComplete : () => {};

    let active = false;
    let index = 0;
    let lastFallback = false;

    function renderCurrent() {
      if (!active || !steps.length) return;
      const step = steps[index];
      try {
        if (typeof step.prepare === 'function') step.prepare();
      } catch (e) {}
      let resolved = null;
      try {
        resolved = resolveTarget(step);
      } catch (e) {
        resolved = null;
      }
      const validRect = resolved && resolved.rect && resolved.rect.width > 0 && resolved.rect.height > 0;
      lastFallback = !validRect;
      onRender({
        active: true,
        index,
        total: steps.length,
        step,
        target: validRect ? resolved : null,
        fallbackCentered: lastFallback,
      });
    }

    function start(startIdx) {
      if (!steps.length) return false;
      active = true;
      index = Math.max(0, Math.min(steps.length - 1, Number(startIdx) || 0));
      renderCurrent();
      return true;
    }

    function goTo(idx) {
      if (!active || !steps.length) return;
      index = Math.max(0, Math.min(steps.length - 1, Number(idx) || 0));
      renderCurrent();
    }

    function next() {
      if (!active) return;
      if (index + 1 >= steps.length) {
        active = false;
        onComplete();
        onExit('complete');
        return;
      }
      index += 1;
      renderCurrent();
    }

    function prev() {
      if (!active || index <= 0) return;
      index -= 1;
      renderCurrent();
    }

    function skip() {
      next();
    }

    function exit(reason) {
      if (!active) return;
      active = false;
      onExit(reason || 'exit');
    }

    function destroy() {
      if (active) exit('destroy');
    }

    return {
      getState: () => ({ active, index, total: steps.length, fallbackCentered: lastFallback }),
      start,
      goTo,
      next,
      prev,
      skip,
      exit,
      refresh: renderCurrent,
      destroy,
    };
  }

  // ===== Semantic Animated Demo Scenes (7 modules × 4 steps) =====
  function renderDemoStageHtml(moduleId, stepIndex, lang) {
    const s = Math.max(0, Math.min(3, Number(stepIndex) || 0));
    const t = (zh, en) => htmlEsc(pick(lang, zh, en));

    if (moduleId === 'quickstart') {
      return (
        '<div class="gd-scene gd-scene-quickstart" data-demo-module="quickstart" data-demo-step="' + s + '">'
        + '<div class="gd-window">'
        +   '<div class="gd-sidebar">'
        +     '<div class="gd-nav-tabs">'
        +       '<span class="gd-pill' + (s === 3 ? ' is-focus' : '') + '">' + t('会话', 'Sessions') + '</span>'
        +       '<span class="gd-pill' + (s <= 2 ? ' is-focus' : '') + '">' + t('联系人', 'Contacts') + '</span>'
        +     '</div>'
        +     '<div class="gd-side-row' + (s === 0 ? ' is-pulse' : '') + '"><span>' + t('全部联系人', 'All Contacts') + '</span><b class="gd-btn-mini' + (s === 0 ? ' is-pri' : '') + '">＋ ' + t('接入', 'Connect') + '</b></div>'
        +     '<div class="gd-contact-mini' + (s >= 2 ? ' is-ready' : '') + '"><i style="--dot:#ba6044"></i><span>Claude Code</span><em>' + (s >= 2 ? t('已就绪', 'Ready') : t('已发现', 'Found')) + '</em></div>'
        +     '<div class="gd-contact-mini' + (s >= 2 ? ' is-ready' : '') + '"><i style="--dot:#168066"></i><span>Codex CLI</span><em>' + (s >= 2 ? t('已就绪', 'Ready') : t('已发现', 'Found')) + '</em></div>'
        +   '</div>'
        +   '<div class="gd-canvas">'
        +     (s === 0
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('接入向导 · 选择类型', 'Connection Wizard') + '</div>'
            + '<div class="gd-grid-2"><div class="gd-tile is-selected"><b>' + t('本机 Harness', 'Local Harness') + '</b><small>CLI / ACP / MCP</small></div>'
            + '<div class="gd-tile"><b>' + t('邀请协作者', 'Invite Guests') + '</b><small>' + t('链接与二维码', 'Link & QR') + '</small></div></div></div>'
          : s === 1
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('自动扫描本机已安装工具…', 'Scanning installed local tools…') + '</div>'
            + '<div class="gd-scan-list">'
            +   '<div class="gd-scan-row is-found"><span>Claude Code</span><span class="gd-tag">CLI</span><span class="gd-check">✓</span></div>'
            +   '<div class="gd-scan-row is-found"><span>OpenAI Codex</span><span class="gd-tag">CLI</span><span class="gd-check">✓</span></div>'
            +   '<div class="gd-scan-row"><span>Cursor / Antigravity</span><span class="gd-tag">MCP</span><span class="gd-check">' + t('配置', 'Setup') + '</span></div>'
            + '</div></div>'
          : s === 2
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('验证通过 · 直接复用本机账号', 'Verified · Native Login Reused') + '</div>'
            + '<div class="gd-verify-badges">'
            +   '<span class="gd-ok-pill">✓ Claude Code · ' + t('登录态正常', 'Signed in') + '</span>'
            +   '<span class="gd-ok-pill">✓ Codex · ' + t('可执行', 'Ready') + '</span>'
            + '</div><div class="gd-sub-note">' + t('无需 API Key，不经第三方中转。', 'No API key required; runs locally.') + '</div></div>'
          : '<div class="gd-chat-mini is-enter">'
            +   '<div class="gd-msg is-me"><b>' + t('你', 'You') + '</b><span>' + t('请简短回复「已就绪」，确认我们可以开始协作。', 'Reply "Ready" to verify collaboration.') + '</span></div>'
            +   '<div class="gd-msg is-ai" style="--dot:#ba6044"><b>Claude</b><span>' + t('已就绪，已读取当前项目目录。', 'Ready — workspace folder detected.') + '</span></div>'
            +   '<div class="gd-msg is-ai" style="--dot:#168066"><b>Codex</b><span>' + t('已就绪，随时可以开始讨论或改代码。', 'Ready to discuss or implement.') + '</span></div>'
            + '</div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    if (moduleId === 'collab') {
      return (
        '<div class="gd-scene gd-scene-collab" data-demo-module="collab" data-demo-step="' + s + '">'
        + '<div class="gd-window gd-window-col">'
        +   '<div class="gd-topbar">'
        +     '<span class="gd-folder-chip">📁 AnY-app <small>main</small></span>'
        +     '<div class="gd-roster">'
        +       '<span class="gd-avatar' + (s >= 2 ? ' is-busy' : '') + '" style="--dot:#ba6044">Claude</span>'
        +       '<span class="gd-avatar' + (s === 1 || s >= 2 ? ' is-focus' : '') + '" style="--dot:#168066">Codex</span>'
        +       '<span class="gd-avatar" style="--dot:#3468cf">Kimi</span>'
        +     '</div>'
        +   '</div>'
        +   '<div class="gd-chat-mini">'
        +     (s === 0
          ? '<div class="gd-project-split is-enter">'
            + '<div class="gd-proj-box is-selected"><b>📁 web-app</b><small>' + t('会话 1：接口设计', 'Room 1: API Design') + '</small><small>' + t('会话 2：性能排查', 'Room 2: Perf Debug') + '</small></div>'
            + '<div class="gd-proj-box"><b>📁 docs-site</b><small>' + t('会话 3：发布文案', 'Room 3: Launch Copy') + '</small></div>'
            + '</div>'
          : s === 1
          ? '<div class="gd-msg is-me is-enter"><b>' + t('你', 'You') + '</b><span><mark class="gd-mention">@codex</mark> ' + t('帮我核查 login.py 的边界条件', 'Check edge cases in login.py') + '</span></div>'
            + '<div class="gd-route-bar is-enter">' + t('将发送给：仅 Codex（其余成员保持安静）', 'Routing to: Codex only (others stay idle)') + '</div>'
          : s === 2
          ? '<div class="gd-msg is-ai is-enter" style="--dot:#ba6044"><b>Claude</b><span>' + t('架构视角：建议把鉴权抽成独立中间件。', 'Architecture: extract auth middleware.') + '</span></div>'
            + '<div class="gd-msg is-ai is-enter" style="--dot:#168066"><b>Codex</b><span>' + t('实现视角：发现 2 处空 token 未拦截，可补单测。', 'Code: found 2 missing empty-token checks.') + '</span></div>'
            + '<div class="gd-route-bar">' + t('共用同一会话上下文 · 各 AI 底层记忆独立', 'Shared room context · independent agent memories') + '</div>'
          : '<div class="gd-quote-box is-enter"><span>↩ ' + t('引用 Claude：把鉴权抽成独立中间件…', 'Quoting Claude: extract auth middleware…') + '</span></div>'
            + '<div class="gd-msg is-me is-enter"><b>' + t('你', 'You') + '</b><span>' + t('这部分怎么兼容老版本客户端？', 'How do we keep legacy clients compatible?') + '</span></div>'
            + '<div class="gd-route-bar">' + t('自动定向回复 Claude · 支持 /compact 单独压缩上下文', 'Auto-targets Claude · /compact per agent') + '</div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    if (moduleId === 'debate') {
      return (
        '<div class="gd-scene gd-scene-debate" data-demo-module="debate" data-demo-step="' + s + '">'
        + '<div class="gd-window gd-window-col">'
        +   '<div class="gd-debate-ribbon">'
        +     '<span class="gd-phase' + (s === 0 ? ' is-on' : '') + '">' + t('设定议题', 'Setup') + '</span>'
        +     '<span class="gd-phase' + (s === 1 ? ' is-on' : '') + '">' + t('R1 盲答', 'R1 Blind') + '</span>'
        +     '<span class="gd-phase' + (s === 2 ? ' is-on' : '') + '">' + t('R2 互评', 'R2 Critique') + '</span>'
        +     '<span class="gd-phase' + (s === 3 ? ' is-on' : '') + '">' + t('总结落锤', 'Summary') + '</span>'
        +   '</div>'
        +   '<div class="gd-debate-body">'
        +     (s === 0
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('发起多 AI 论道', 'Start Multi-AI Debate') + '</div>'
            + '<div class="gd-kv"><span>' + t('议题', 'Topic') + '</span><b>' + t('热更新采用增量包还是全量安装包？', 'Incremental bundle vs full installer?') + '</b></div>'
            + '<div class="gd-kv"><span>' + t('参辩', 'Members') + '</span><b>Claude · Codex · Kimi</b></div>'
            + '<div class="gd-kv"><span>' + t('总结人', 'Chair') + '</span><b>Claude · ' + t('最多 3 轮', 'Max 3 rounds') + '</b></div></div>'
          : s === 1
          ? '<div class="gd-blind-grid is-enter">'
            + '<div class="gd-blind-card" style="--dot:#ba6044"><b>Claude</b><small>' + t('独立作答中 · 互不可见', 'Answering blindly') + '</small><p>' + t('推荐增量包 + ABI 校验，提速 10 倍。', 'Incremental bundle + ABI gate: 10x faster.') + '</p></div>'
            + '<div class="gd-blind-card" style="--dot:#168066"><b>Codex</b><small>' + t('独立作答中 · 互不可见', 'Answering blindly') + '</small><p>' + t('需带哈希校验与自动回滚防砖。', 'Needs SHA-256 + rollback safety.') + '</p></div>'
            + '</div>'
          : s === 2
          ? '<div class="gd-chat-mini is-enter">'
            + '<div class="gd-msg is-ai" style="--dot:#168066"><b>Codex · R2</b><span>' + t('同意 Claude 的 ABI 门禁，但便携版缺写权限时应自动降级全量包。', 'Agree on ABI gate, but add fallback for read-only portable dirs.') + '</span></div>'
            + '<div class="gd-msg is-skip"><b>Kimi · R2</b><span>' + t('无新增分歧，本轮自动跳过。', 'No new objections — skipped automatically.') + '</span></div>'
            + '</div>'
          : '<div class="gd-summary-box is-enter">'
            + '<div class="gd-summary-head">★ ' + t('总结人 · Claude 输出结论', 'Chair Summary · Claude') + '</div>'
            + '<ul><li>' + t('默认启用增量热更新 + SHA-256 校验与启动回滚', 'Ship verified incremental bundles with rollback') + '</li>'
            + '<li>' + t('原生依赖变更或便携版无权限时自动回退全量包', 'Fallback to full installer on ABI bump or read-only dir') + '</li></ul>'
            + '<div class="gd-route-bar">' + t('支持 /debate-finish 提前收尾 · /debate-continue 追加续论', '/debate-finish early · /debate-continue for follow-up') + '</div></div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    if (moduleId === 'safety') {
      return (
        '<div class="gd-scene gd-scene-safety" data-demo-module="safety" data-demo-step="' + s + '">'
        + '<div class="gd-window gd-window-col">'
        +   '<div class="gd-topbar">'
        +     '<span class="gd-mode-pill ' + (s === 0 ? 'is-discuss' : 'is-work') + '">' + (s === 0 ? t('讨论模式 · 只读保护', 'Discuss · Read-only') : t('干活模式 · 护栏开启', 'Work · Guarded')) + '</span>'
        +     '<span class="gd-tag">' + (s >= 2 ? t('🔒 文件锁生效中', '🔒 File Lock Active') : t('权限受控', 'Scoped Permissions')) + '</span>'
        +   '</div>'
        +   '<div class="gd-safety-body">'
        +     (s === 0
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('讨论模式：只出方案，不改文件', 'Discuss Mode: Plan First, Zero File Edits') + '</div>'
            + '<div class="gd-safe-row"><span>Claude / Codex</span><span class="gd-ok-pill">' + t('受支持调用自动只读', 'Read-only enforced') + '</span></div>'
            + '<div class="gd-sub-note">' + t('放心头脑风暴，确认方案后再放行修改。', 'Brainstorm safely before granting write access.') + '</div></div>'
          : s === 1
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('干活模式 + 成员级权限开关', 'Work Mode + Per-Member Permissions') + '</div>'
            + '<div class="gd-safe-row"><span>Codex</span><span class="gd-toggle is-on">' + t('允许干活 ✓', 'Allow Work ✓') + '</span></div>'
            + '<div class="gd-safe-row"><span>Claude</span><span class="gd-toggle">' + t('仅参与评审', 'Review Only') + '</span></div></div>'
          : s === 2
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('文件锁防冲突', 'File Lock Prevents Conflicts') + '</div>'
            + '<div class="gd-lock-row"><code>bridge/updater.py</code><span class="gd-lock-badge">' + t('🔒 Codex 编辑中', '🔒 Locked by Codex') + '</span></div>'
            + '<div class="gd-lock-row"><code>static/app.css</code><span class="gd-lock-badge is-user">' + t('🔒 我在改…（已锁定）', '🔒 Locked by You') + '</span></div>'
            + '<div class="gd-sub-note">' + t('其他 AI 请求改同一文件会被安全拦住，避免互相覆盖。', 'Concurrent writes to locked files are blocked automatically.') + '</div></div>'
          : '<div class="gd-diff-box is-enter">'
            + '<div class="gd-diff-head"><span>Step #4 · <code>bridge/updater.py</code> (+12 / -3)</span><b class="gd-undo-btn">↶ ' + t('撤回此步', 'Undo Step') + '</b></div>'
            + '<div class="gd-diff-line is-del">- timeout = 5</div>'
            + '<div class="gd-diff-line is-add">+ timeout = max(5, configured_timeout)</div>'
            + '<div class="gd-sub-note">' + t('写入私有 Git 索引，不污染你的 git status。', 'Stored in private Git index — git status stays clean.') + '</div></div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    if (moduleId === 'models-skills') {
      return (
        '<div class="gd-scene gd-scene-models" data-demo-module="models-skills" data-demo-step="' + s + '">'
        + '<div class="gd-window gd-window-col">'
        +   '<div class="gd-models-body">'
        +     (s === 0
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('单成员独立切模型，不阻塞忙成员', 'Per-Member Model Switching') + '</div>'
            + '<div class="gd-safe-row"><span>Claude</span><span class="gd-tag is-busy">' + t('运行中锁定', 'Busy · Locked') + '</span></div>'
            + '<div class="gd-safe-row"><span>Codex</span><span class="gd-ok-pill">gpt-5.4 · high ▾</span></div>'
            + '<div class="gd-sub-note">' + t('随时给空闲成员换模型与思考强度。', 'Adjust idle agents without interrupting active work.') + '</div></div>'
          : s === 1
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('扩展中心 · 技能 / 插件 / MCP', 'Extensions · Skills / Plugins / MCP') + '</div>'
            + '<div class="gd-chip-row"><span class="gd-pill is-focus">' + t('技能 (6)', 'Skills (6)') + '</span><span class="gd-pill">' + t('插件 (2)', 'Plugins (2)') + '</span><span class="gd-pill">MCP (3)</span></div>'
            + '<div class="gd-scan-row is-found"><span>code-review-checklist</span><span class="gd-tag">' + t('项目', 'Project') + '</span></div>'
            + '<div class="gd-scan-row is-found"><span>systematic-debugging</span><span class="gd-tag">' + t('个人', 'User') + '</span></div></div>'
          : s === 2
          ? '<div class="gd-slash-pop is-enter">'
            + '<div class="gd-slash-item is-active"><code>/debate</code><span>' + t('发起多 AI 论道', 'Start multi-AI debate') + '</span></div>'
            + '<div class="gd-slash-item"><code>/mode work</code><span>' + t('切换干活模式', 'Switch to Work mode') + '</span></div>'
            + '<div class="gd-slash-item"><code>/compact</code><span>' + t('压缩成员上下文', 'Compact context') + '</span></div>'
            + '<div class="gd-slash-input">/de<span class="gd-caret"></span></div></div>'
          : '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('与原生终端无缝交接', 'Seamless Native Terminal Handoff') + '</div>'
            + '<div class="gd-term-line">$ /handoff codex  →  <code>codex resume 019a...</code></div>'
            + '<div class="gd-term-line">$ /return codex   →  ' + t('已收回到 AnY 会话', 'Resumed inside AnY') + '</div>'
            + '<div class="gd-sub-note">' + t('保留底层上下文，想用原生 CLI 时随时切出去。', 'Keep full native context when stepping into your CLI.') + '</div></div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    if (moduleId === 'remote-invite') {
      return (
        '<div class="gd-scene gd-scene-remote" data-demo-module="remote-invite" data-demo-step="' + s + '">'
        + '<div class="gd-window gd-window-col">'
        +   '<div class="gd-remote-body">'
        +     (s === 0
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('主机网络访问模式', 'Host Network Access Mode') + '</div>'
            + '<div class="gd-grid-3">'
            +   '<div class="gd-tile"><b>' + t('仅本机', 'Local') + '</b><small>127.0.0.1</small></div>'
            +   '<div class="gd-tile is-selected"><b>' + t('私有网络 / 自建', 'Private / Self-hosted') + '</b><small>' + t('局域网 / 反代域名', 'LAN / Custom URL') + '</small></div>'
            +   '<div class="gd-tile"><b>' + t('AnY 云中继', 'AnY Relay') + '</b><small>' + t('即将上线', 'Coming soon') + '</small></div>'
            + '</div></div>'
          : s === 1
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('邀请协作者 · 单会话权限隔离', 'Invite Guest · Per-Room Permissions') + '</div>'
            + '<div class="gd-invite-split">'
            +   '<div class="gd-qr-mock" aria-hidden="true"><span></span><span></span><span></span><span></span></div>'
            +   '<div class="gd-perm-list"><div>✓ ' + t('读取当前会话消息', 'Read this room') + '</div><div>✓ ' + t('参与发言讨论', 'Send messages') + '</div><div>☐ ' + t('唤起指定 AI（可选）', 'Trigger AI (optional)') + '</div></div>'
            + '</div></div>'
          : s === 2
          ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('挂载其他设备上的 Harness', 'Mount Remote Harness') + '</div>'
            + '<div class="gd-bridge-flow">'
            +   '<span class="gd-node-box">' + t('你的 AnY 主机', 'Your AnY Host') + '</span>'
            +   '<span class="gd-arrow">⇄ ' + t('加密凭证 · 无需入站端口', 'Token · No inbound port') + ' ⇄</span>'
            +   '<span class="gd-node-box">' + t('同事的成员连接端', 'Peer Connector') + '</span>'
            + '</div></div>'
          : '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('配对「我的设备」', 'Pair Personal Device') + '</div>'
            + '<div class="gd-code-pair"><span class="gd-digits">4 8 2 · 9 1 7</span><span class="gd-ok-pill">' + t('批准登录 · 30天有效', 'Approve · 30d TTL') + '</span></div>'
            + '<div class="gd-sub-note">' + t('手机扫码或输入 6 位码，随时查看进度、审批工具操作，怀疑泄露可一键撤销。', 'Control sessions & approvals from phone; revoke anytime.') + '</div></div>')
        +   '</div>'
        + '</div></div>'
      );
    }

    // Default: board-shortcuts
    return (
      '<div class="gd-scene gd-scene-board" data-demo-module="board-shortcuts" data-demo-step="' + s + '">'
      + '<div class="gd-window gd-window-col">'
      +   '<div class="gd-board-body">'
      +     (s === 0
        ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('会议目标（自动注入每次 AI 调用）', 'Room Goal (Injected on Every AI Turn)') + '</div>'
          + '<div class="gd-goal-box">' + t('完成 2.8 版应用内动态教学与官网 CLI 文档，确保全端同步且零死链。', 'Ship in-app dynamic guide and website CLI docs with zero broken links.') + '</div></div>'
        : s === 1
        ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('人机共享看板 · 待办与公告', 'Shared Board · Todos & Notes') + '</div>'
          + '<div class="gd-todo-row is-done">☑ ' + t('完成 7 大功能动态演示脚本', 'Finalize 7 feature demo scripts') + '</div>'
          + '<div class="gd-todo-row">☐ ' + t('补充官网 cli.html 命令速查', 'Publish website cli.html reference') + '</div>'
          + '<div class="gd-todo-row is-note">📌 ' + t('公告：教学入口只放在设置内', 'Note: Guide lives strictly inside Settings') + '</div></div>'
        : s === 2
        ? '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('一键整理并落盘 → 产出栏', 'Wrap Up → Output Artifacts') + '</div>'
          + '<div class="gd-scan-row is-found"><span>📄 wrapup-2026-12-10.md</span><span class="gd-ok-pill">' + t('已落盘', 'Saved') + '</span></div>'
          + '<div class="gd-sub-note">' + t('自动提炼讨论结论、已修改文件与未完成待办。', 'Captures summary, changed files, and open action items.') + '</div></div>'
        : '<div class="gd-card-pop is-enter"><div class="gd-card-title">' + t('高频效率快捷键', 'Essential Shortcuts') + '</div>'
          + '<div class="gd-kbd-grid">'
          +   '<div><kbd>Ctrl+K</kbd><span>' + t('搜索会话', 'Search') + '</span></div>'
          +   '<div><kbd>Ctrl+B</kbd><span>' + t('左侧栏', 'Sidebar') + '</span></div>'
          +   '<div><kbd>Ctrl+\\</kbd><span>' + t('右侧看板', 'Inspector') + '</span></div>'
          +   '<div><kbd>Ctrl+F</kbd><span>' + t('搜消息', 'Find') + '</span></div>'
          + '</div></div>')
      +   '</div>'
      + '</div></div>'
    );
  }

  // ===== Live Spotlight DOM Runner =====
  let activeSpotlight = null;

  function isElementVisible(el) {
    if (!el || typeof el.getBoundingClientRect !== 'function') return false;
    if (el.hidden) return false;
    try {
      const style = typeof getComputedStyle === 'function' ? getComputedStyle(el) : null;
      if (style && (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0')) return false;
      const rect = el.getBoundingClientRect();
      if (!(rect.width > 0 && rect.height > 0)) return false;
      const vw = (typeof window !== 'undefined' && window.innerWidth) || 1280;
      const vh = (typeof window !== 'undefined' && window.innerHeight) || 800;
      if (rect.right <= 0 || rect.left >= vw || rect.bottom <= 0 || rect.top >= vh) return false;
      return true;
    } catch (e) {
      return false;
    }
  }

  function isSideInspectorOpen() {
    if (typeof document === 'undefined') return false;
    const side = document.getElementById('side');
    return Boolean(
      (side && side.classList && side.classList.contains('on'))
      || (document.body && document.body.classList && document.body.classList.contains('meeting-side-docked'))
    );
  }

  function applyStepPrepare(prepareSpec, snapshot) {
    if (!prepareSpec || typeof document === 'undefined') return false;
    let animated = false;
    const vw = (typeof window !== 'undefined' && window.innerWidth) || 1280;
    if (prepareSpec.nav) {
      if (typeof root.switchNavPane === 'function') {
        root.switchNavPane(prepareSpec.nav);
      } else {
        const btn = document.getElementById(prepareSpec.nav === 'contacts' ? 'navContactsButton' : 'navSessionsButton');
        if (btn && typeof btn.click === 'function') btn.click();
      }
      if (vw < 850 && document.body && !document.body.classList.contains('nav-open')) {
        snapshot.openedMobileNav = true;
        document.body.classList.add('nav-open');
        animated = true;
      } else if (document.body && document.body.classList.contains('nav-collapsed')) {
        snapshot.uncollapsedNav = true;
        const toggle = document.getElementById('navToggle');
        if (toggle && typeof toggle.click === 'function') toggle.click();
        animated = true;
      }
    }
    if (prepareSpec.side) {
      const wasOpen = isSideInspectorOpen();
      if (!wasOpen) {
        snapshot.openedSide = true;
        animated = true;
      }
      if (typeof root.openInspectorTab === 'function') {
        root.openInspectorTab(prepareSpec.side);
      } else {
        if (!wasOpen && typeof root.setMeetingSide === 'function') root.setMeetingSide(true);
        const tabBtn = document.querySelector('[data-side-tab="' + prepareSpec.side + '"]');
        if (tabBtn && typeof tabBtn.click === 'function') tabBtn.click();
      }
    }
    return animated;
  }

  function restorePrepareSnapshot(snapshot) {
    if (!snapshot || typeof document === 'undefined') return;
    if (snapshot.openedSide) {
      const sideDocked = Boolean(document.body && document.body.classList && document.body.classList.contains('meeting-side-docked'));
      if (!sideDocked) {
        if (typeof root.setMeetingSide === 'function') root.setMeetingSide(false);
        else {
          const closeBtn = document.getElementById('sideX');
          if (closeBtn && typeof closeBtn.click === 'function') closeBtn.click();
        }
      }
    }
    if (snapshot.openedMobileNav && document.body) {
      document.body.classList.remove('nav-open');
    }
    if (snapshot.uncollapsedNav && document.body && !document.body.classList.contains('nav-collapsed')) {
      const navClose = document.getElementById('navClose');
      if (navClose && typeof navClose.click === 'function') navClose.click();
    }
  }

  function stopTour() {
    if (activeSpotlight) {
      const inst = activeSpotlight;
      activeSpotlight = null;
      inst.destroy();
    }
  }

  function startTour(tourId, options) {
    if (typeof document === 'undefined') return false;
    stopTour();

    const opts = options || {};
    const lang = opts.lang || 'zh-CN';
    const isQuick = tourId === 'quick';
    const mod = isQuick ? null : GUIDE_MODULES.find(m => m.id === tourId);
    const rawSteps = isQuick ? QUICK_TOUR_STEPS : (mod ? mod.tourSteps : []);
    if (!rawSteps.length) return false;

    const tourLabel = isQuick
      ? pick(lang, '新手全景导览', 'Quick Interface Tour')
      : pick(lang, mod.title, mod.titleEn);

    if (typeof opts.onCloseModal === 'function') opts.onCloseModal();
    else if (typeof root.hideModal === 'function') root.hideModal();

    const snapshot = { openedSide: false, uncollapsedNav: false, openedMobileNav: false };
    let settleTimer = null;
    const overlay = document.createElement('div');
    overlay.className = 'guide-spotlight-root';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', tourLabel);
    overlay.innerHTML =
      '<div class="guide-spotlight-backdrop"></div>'
      + '<div class="guide-spotlight-ring" hidden></div>'
      + '<div class="guide-spotlight-card" tabindex="-1"></div>';
    document.body.appendChild(overlay);

    const ringEl = overlay.querySelector('.guide-spotlight-ring');
    const cardEl = overlay.querySelector('.guide-spotlight-card');

    const steps = rawSteps.map(s => Object.assign({}, s, {
      prepare: () => {
        const animated = applyStepPrepare(s.prepare, snapshot);
        if (animated) {
          if (settleTimer) clearTimeout(settleTimer);
          settleTimer = setTimeout(() => {
            settleTimer = null;
            if (activeSpotlight === ctrl) ctrl.refresh();
          }, 250);
        }
      },
    }));

    function placeCard(rect) {
      const vw = window.innerWidth || 1024;
      const vh = window.innerHeight || 768;
      const cw = Math.min(360, vw - 24);
      cardEl.style.width = cw + 'px';
      const ch = cardEl.offsetHeight || 200;
      if (overlay.classList) overlay.classList.toggle('is-fallback', !rect);

      if (!rect) {
        ringEl.hidden = true;
        cardEl.classList.add('is-centered');
        cardEl.style.left = Math.max(12, Math.round((vw - cw) / 2)) + 'px';
        cardEl.style.top = Math.max(12, Math.round((vh - ch) / 2)) + 'px';
        return;
      }

      const pad = 6;
      const rx = Math.max(4, rect.left - pad);
      const ry = Math.max(4, rect.top - pad);
      const rw = Math.min(vw - rx - 4, rect.width + pad * 2);
      const rh = Math.min(vh - ry - 4, rect.height + pad * 2);

      ringEl.hidden = false;
      ringEl.style.left = rx + 'px';
      ringEl.style.top = ry + 'px';
      ringEl.style.width = rw + 'px';
      ringEl.style.height = rh + 'px';

      cardEl.classList.remove('is-centered');
      const gap = 14;
      let top = ry + rh + gap;
      let left = rx;
      if (top + ch > vh - 12) {
        top = ry - ch - gap;
      }
      if (top < 12) {
        // Place beside target if vertical space is tight
        top = Math.max(12, Math.min(vh - ch - 12, ry));
        left = (rx + rw + gap + cw <= vw - 12) ? (rx + rw + gap) : Math.max(12, rx - cw - gap);
      }
      left = Math.max(12, Math.min(vw - cw - 12, left));
      cardEl.style.left = Math.round(left) + 'px';
      cardEl.style.top = Math.round(top) + 'px';
    }

    function onKeyDown(e) {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        ctrl.exit('esc');
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        ctrl.next();
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        ctrl.prev();
      }
    }

    function onViewportChange() {
      ctrl.refresh();
    }

    const ctrl = createSpotlightController({
      steps,
      resolveTarget: step => {
        const el = step.target ? document.querySelector(step.target) : null;
        if (!isElementVisible(el)) return null;
        try { el.scrollIntoView?.({ block: 'nearest', inline: 'nearest' }); } catch (e) {}
        const rect = el.getBoundingClientRect();
        return { el, rect };
      },
      onRender: st => {
        const stepTitle = pick(lang, st.step.title, st.step.titleEn);
        const stepBody = pick(lang, st.step.body, st.step.bodyEn);
        const fallbackNote = st.fallbackCentered
          ? '<p class="guide-spot-fallback">' + htmlEsc(pick(
              lang,
              '提示：当前界面状态未显示此控件（例如尚未打开会话），你仍可先阅读说明或继续下一步。',
              'Note: This control is hidden in the current view (e.g. no active session). You can keep reading or continue.'
            )) + '</p>'
          : '';
        const dots = steps.map((_, idx) =>
          '<button type="button" class="guide-spot-dot' + (idx === st.index ? ' is-active' : (idx < st.index ? ' is-done' : ''))
          + '" data-spot-goto="' + idx + '" aria-label="' + htmlEsc(pick(lang, '第 ' + (idx + 1) + ' 步', 'Step ' + (idx + 1))) + '">'
          + (idx + 1) + '</button>'
        ).join('');
        const isLast = st.index + 1 >= st.total;

        cardEl.innerHTML =
          '<div class="guide-spot-head">'
          +   '<span class="guide-spot-kicker">' + htmlEsc(tourLabel) + ' · ' + (st.index + 1) + '/' + st.total + '</span>'
          +   '<button type="button" class="guide-spot-close" data-spot-action="exit" aria-label="' + htmlEsc(pick(lang, '退出导览', 'Exit tour')) + '">&times;</button>'
          + '</div>'
          + '<h4 class="guide-spot-title">' + htmlEsc(stepTitle) + '</h4>'
          + '<p class="guide-spot-body">' + htmlEsc(stepBody) + '</p>'
          + fallbackNote
          + '<div class="guide-spot-dots" role="tablist" aria-label="' + htmlEsc(pick(lang, '导览步骤', 'Tour steps')) + '">' + dots + '</div>'
          + '<div class="guide-spot-actions">'
          +   '<button type="button" class="guide-spot-link" data-spot-action="return-guide">' + htmlEsc(pick(lang, '返回使用教学', 'Back to Guide')) + '</button>'
          +   '<div class="guide-spot-nav">'
          +     '<button type="button" data-spot-action="prev"' + (st.index === 0 ? ' disabled' : '') + '>' + htmlEsc(pick(lang, '上一步', 'Prev')) + '</button>'
          +     (!isLast ? '<button type="button" class="subtle" data-spot-action="skip">' + htmlEsc(pick(lang, '跳过此步', 'Skip')) + '</button>' : '')
          +     '<button type="button" class="pri" data-spot-action="next">' + htmlEsc(isLast ? pick(lang, '完成', 'Done') : pick(lang, '下一步', 'Next')) + '</button>'
          +   '</div>'
          + '</div>';

        placeCard(st.target ? st.target.rect : null);
        cardEl.focus?.();
      },
      onComplete: () => {
        markTourCompleted(tourId);
      },
      onExit: reason => {
        if (settleTimer) {
          clearTimeout(settleTimer);
          settleTimer = null;
        }
        window.removeEventListener('keydown', onKeyDown, true);
        window.removeEventListener('resize', onViewportChange);
        window.removeEventListener('scroll', onViewportChange, true);
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        restorePrepareSnapshot(snapshot);
        if (activeSpotlight === ctrl) activeSpotlight = null;
        if (reason === 'return-guide') {
          if (typeof opts.onReturnToGuide === 'function') opts.onReturnToGuide(mod ? mod.id : '');
          else if (typeof root.openAppSettings === 'function') root.openAppSettings('tutorial');
        }
      },
    });

    overlay.addEventListener('click', e => {
      const gotoBtn = e.target.closest('[data-spot-goto]');
      if (gotoBtn) {
        ctrl.goTo(Number(gotoBtn.dataset.spotGoto));
        return;
      }
      const actBtn = e.target.closest('[data-spot-action]');
      if (!actBtn) return;
      const act = actBtn.dataset.spotAction;
      if (act === 'prev') ctrl.prev();
      else if (act === 'next') ctrl.next();
      else if (act === 'skip') ctrl.skip();
      else if (act === 'exit') ctrl.exit('close');
      else if (act === 'return-guide') ctrl.exit('return-guide');
    });

    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('resize', onViewportChange);
    window.addEventListener('scroll', onViewportChange, true);
    activeSpotlight = ctrl;
    return ctrl.start(0);
  }

  // ===== Deep Actions from Feature Tutorials =====
  function runDeepAction(actionId, options) {
    const opts = options || {};
    const returnToGuide = () => {
      if (typeof opts.openTab === 'function') opts.openTab('tutorial');
      else if (typeof root.openAppSettings === 'function') root.openAppSettings('tutorial');
    };
    const pushBack = () => {
      if (typeof root.pushModalBack === 'function') root.pushModalBack(returnToGuide);
    };

    if (actionId === 'connect') {
      pushBack();
      if (typeof root.startConnectionWizard === 'function') root.startConnectionWizard('', 'ai');
      else if (typeof root.openConnection === 'function') root.openConnection();
    } else if (actionId === 'open-debate') {
      const hasRoom = Boolean(root.S && root.S.meeting);
      const btn = typeof document !== 'undefined' ? document.getElementById('debateBtn') : null;
      if (!hasRoom || !btn || btn.disabled) {
        const msg = pick(opts.lang || 'zh-CN', '请先打开或新建一场包含 AI 成员的会话，再发起多 AI 论道。', 'Open or create a session with AI members first to start a Multi-AI Debate.');
        if (typeof root.uiAlert === 'function') root.uiAlert(msg, { title: pick(opts.lang || 'zh-CN', '暂无法发起论道', 'No Active Session') });
        return;
      }
      pushBack();
      if (typeof root.openDebate === 'function') root.openDebate();
      else btn.click();
    } else if (actionId === 'open-extensions') {
      if (typeof opts.openTab === 'function') opts.openTab('extensions');
      else if (typeof root.openAppSettings === 'function') root.openAppSettings('extensions');
    } else if (actionId === 'open-personal-devices') {
      if (typeof opts.openTab === 'function') opts.openTab('personal');
      else if (typeof root.openAppSettings === 'function') root.openAppSettings('personal');
    } else if (actionId === 'open-changes' || actionId === 'open-board') {
      if (typeof opts.onCloseModal === 'function') opts.onCloseModal();
      else if (typeof root.hideModal === 'function') root.hideModal();
      const targetTab = actionId === 'open-changes' ? 'changes' : 'board';
      if (typeof root.openInspectorTab === 'function') {
        root.openInspectorTab(targetTab);
      } else {
        if (!isSideInspectorOpen() && typeof root.setMeetingSide === 'function') root.setMeetingSide(true);
        document.querySelector('[data-side-tab="' + targetTab + '"]')?.click?.();
      }
    } else if (actionId === 'focus-composer') {
      if (typeof opts.onCloseModal === 'function') opts.onCloseModal();
      else if (typeof root.hideModal === 'function') root.hideModal();
      const ta = document.getElementById('ta');
      if (ta) {
        ta.focus();
        if (!ta.value) {
          ta.value = '@';
          ta.dispatchEvent(new Event('input', { bubbles: true }));
        }
      }
    }
  }

  // ===== Settings Workbench Renderer =====
  function renderInSettings(container, options) {
    if (!container) return { destroy() {} };
    const opts = options || {};
    const lang = opts.lang || 'zh-CN';
    const reducedMotion = Boolean(
      typeof window !== 'undefined'
      && typeof window.matchMedia === 'function'
      && window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );

    let progress = loadGuideProgress();
    let searchQuery = '';
    let selectedId = opts.initialModuleId || progress.lastModuleId || GUIDE_MODULES[0].id;
    if (!GUIDE_MODULES.some(m => m.id === selectedId)) selectedId = GUIDE_MODULES[0].id;
    let demoCtrl = null;
    let destroyed = false;

    function destroyDemo() {
      if (demoCtrl) {
        demoCtrl.destroy();
        demoCtrl = null;
      }
    }

    function selectModule(moduleId) {
      if (!GUIDE_MODULES.some(m => m.id === moduleId)) return;
      selectedId = moduleId;
      progress = markModuleVisited(moduleId);
      renderAll();
    }

    function renderStageAndCaption(mod, state) {
      const stageHost = container.querySelector('#guideStageCanvas');
      const captionEl = container.querySelector('#guideStepCaption');
      const playBtn = container.querySelector('[data-demo-ctrl="toggle"]');
      const barFill = container.querySelector('#guideProgressFill');
      if (!stageHost) return;

      stageHost.innerHTML = renderDemoStageHtml(mod.id, state.step, lang);
      const stepInfo = mod.demoSteps[state.step] || mod.demoSteps[0];
      if (captionEl) {
        captionEl.innerHTML =
          '<span class="guide-step-counter">' + (state.step + 1) + ' / ' + state.stepCount + '</span>'
          + '<strong>' + htmlEsc(pick(lang, stepInfo.label, stepInfo.labelEn)) + '</strong>'
          + '<span>' + htmlEsc(pick(lang, stepInfo.caption, stepInfo.captionEn)) + '</span>';
      }
      container.querySelectorAll('[data-demo-step-btn]').forEach(btn => {
        const idx = Number(btn.dataset.demoStepBtn);
        btn.setAttribute('aria-selected', String(idx === state.step));
        btn.classList.toggle('is-active', idx === state.step);
      });
      if (playBtn) {
        playBtn.textContent = state.playing
          ? pick(lang, '暂停', 'Pause')
          : pick(lang, '播放', 'Play');
        playBtn.setAttribute('aria-pressed', String(state.playing));
      }
      if (barFill) {
        barFill.style.width = Math.round(((state.step + 1) / state.stepCount) * 100) + '%';
      }
    }

    function renderAll() {
      if (destroyed) return;
      destroyDemo();
      progress = markModuleVisited(selectedId);

      const filtered = filterGuideModules(searchQuery, lang);
      const currentMod = filtered.find(m => m.id === selectedId) || filtered[0] || GUIDE_MODULES[0];
      if (currentMod) selectedId = currentMod.id;

      const visitedCount = progress.visitedModules.filter(id => GUIDE_MODULES.some(m => m.id === id)).length;

      const navItemsHtml = filtered.length
        ? filtered.map(m => {
            const active = m.id === currentMod.id;
            const visited = progress.visitedModules.includes(m.id);
            const toured = progress.completedTours.includes(m.id);
            return (
              '<button type="button" class="guide-nav-item' + (active ? ' is-active' : '') + '" data-guide-mod="' + htmlEsc(m.id) + '" aria-current="' + (active ? 'true' : 'false') + '">'
              + '<span class="guide-nav-num">' + htmlEsc(m.order) + '</span>'
              + '<span class="guide-nav-text">'
              +   '<b>' + htmlEsc(pick(lang, m.title, m.titleEn)) + '</b>'
              +   '<small>' + htmlEsc(pick(lang, m.badge, m.badgeEn)) + '</small>'
              + '</span>'
              + '<span class="guide-nav-status' + (toured ? ' is-toured' : (visited ? ' is-visited' : '')) + '" title="'
              + htmlEsc(toured ? pick(lang, '已完成界面导览', 'Tour completed') : (visited ? pick(lang, '已浏览', 'Viewed') : '')) + '">'
              + (toured ? '★' : (visited ? '✓' : '')) + '</span>'
              + '</button>'
            );
          }).join('')
        : '<div class="guide-empty-search">' + htmlEsc(pick(lang, '没有匹配的功能教程，换个关键词试试。', 'No matching tutorials. Try another keyword.')) + '</div>';

      const stepsPillsHtml = currentMod.demoSteps.map((st, idx) =>
        '<button type="button" role="tab" class="guide-step-pill' + (idx === 0 ? ' is-active' : '') + '" data-demo-step-btn="' + idx + '" aria-selected="' + String(idx === 0) + '">'
        + '<i>' + (idx + 1) + '</i><span>' + htmlEsc(pick(lang, st.label, st.labelEn)) + '</span></button>'
      ).join('');

      const tutSteps = pick(lang, currentMod.tutorial.steps, currentMod.tutorial.stepsEn);
      const tutTips = pick(lang, currentMod.tutorial.tips, currentMod.tutorial.tipsEn);
      const tutShortcuts = pick(lang, currentMod.tutorial.shortcuts, currentMod.tutorial.shortcutsEn);
      const tutCommands = currentMod.tutorial.commands || [];

      container.innerHTML =
        '<div class="guide-center">'
        + '<div class="guide-toolbar">'
        +   '<label class="guide-search-wrap"><input type="search" id="guideSearchInput" value="' + htmlEsc(searchQuery) + '" placeholder="' + htmlEsc(pick(lang, '搜索功能、命令或关键词（如 论道、/undo、设备）…', 'Search features, commands, or keywords…')) + '"></label>'
        +   '<div class="guide-toolbar-right">'
        +     '<span class="guide-progress-pill">' + htmlEsc(pick(lang, '已了解 ', 'Viewed ')) + visitedCount + ' / ' + GUIDE_MODULES.length + '</span>'
        +     '<button type="button" class="subtle" data-guide-action="reset-progress">' + htmlEsc(pick(lang, '重置', 'Reset')) + '</button>'
        +     '<button type="button" class="pri" data-guide-action="quick-tour">' + htmlEsc(pick(lang, '▶ 新手全景导览', '▶ Quick UI Tour')) + '</button>'
        +   '</div>'
        + '</div>'
        + '<div class="guide-layout">'
        +   '<aside class="guide-sidebar" aria-label="' + htmlEsc(pick(lang, '功能教学目录', 'Tutorial modules')) + '">' + navItemsHtml + '</aside>'
        +   '<section class="guide-detail">'
        +     '<div class="guide-detail-head">'
        +       '<div class="guide-detail-title">'
        +         '<span class="guide-badge">' + htmlEsc(pick(lang, currentMod.badge, currentMod.badgeEn)) + '</span>'
        +         '<h4>' + htmlEsc(pick(lang, currentMod.title, currentMod.titleEn)) + '</h4>'
        +         '<p>' + htmlEsc(pick(lang, currentMod.summary, currentMod.summaryEn)) + '</p>'
        +       '</div>'
        +       '<div class="guide-detail-actions">'
        +         '<button type="button" class="pri" data-guide-action="feature-tour">' + htmlEsc(pick(lang, '在界面上带我走一遍', 'Walk Me Through UI')) + '</button>'
        +         '<button type="button" data-guide-action="deep-action">' + htmlEsc(pick(lang, currentMod.deepAction.label, currentMod.deepAction.labelEn)) + '</button>'
        +       '</div>'
        +     '</div>'
        +     '<div class="guide-stage" id="guideStage">'
        +       '<div class="guide-stage-steps" role="tablist">' + stepsPillsHtml + '</div>'
        +       '<div class="guide-stage-canvas" id="guideStageCanvas"></div>'
        +       '<div class="guide-stage-bar">'
        +         '<div class="guide-stage-progress"><div id="guideProgressFill" class="guide-stage-progress-fill"></div></div>'
        +         '<div class="guide-stage-footer">'
        +           '<div class="guide-step-caption" id="guideStepCaption"></div>'
        +           '<div class="guide-stage-controls">'
        +             '<button type="button" data-demo-ctrl="prev">' + htmlEsc(pick(lang, '上一步', 'Prev')) + '</button>'
        +             '<button type="button" data-demo-ctrl="toggle">' + htmlEsc(pick(lang, '暂停', 'Pause')) + '</button>'
        +             '<button type="button" data-demo-ctrl="next">' + htmlEsc(pick(lang, '下一步', 'Next')) + '</button>'
        +             '<button type="button" class="subtle" data-demo-ctrl="replay">' + htmlEsc(pick(lang, '重播', 'Replay')) + '</button>'
        +           '</div>'
        +         '</div>'
        +       '</div>'
        +     '</div>'
        +     '<div class="guide-tutorial">'
        +       '<div class="guide-tut-block"><h5>' + htmlEsc(pick(lang, '操作步骤', 'How to Use')) + '</h5>'
        +         '<ol class="guide-tut-steps">' + tutSteps.map(s => '<li>' + formatInlineCode(s) + '</li>').join('') + '</ol>'
        +       '</div>'
        +       '<div class="guide-tut-grid">'
        +         '<div class="guide-tut-card"><h5>' + htmlEsc(pick(lang, '要点与边界', 'Key Notes')) + '</h5>'
        +           '<ul>' + tutTips.map(s => '<li>' + formatInlineCode(s) + '</li>').join('') + '</ul>'
        +         '</div>'
        +         '<div class="guide-tut-card"><h5>' + htmlEsc(pick(lang, '关联命令与快捷键', 'Commands & Shortcuts')) + '</h5>'
        +           '<div class="guide-chip-list">'
        +             tutCommands.map(c => '<code class="guide-cmd-chip">' + htmlEsc(c) + '</code>').join('')
        +             tutShortcuts.map(k => '<span class="guide-kbd-chip">' + htmlEsc(k) + '</span>').join('')
        +           '</div>'
        +         '</div>'
        +       '</div>'
        +       (currentMod.id === 'quickstart'
          ? '<div class="guide-live-check"><h5>' + htmlEsc(pick(lang, '当前会话就绪自检', 'Live Room Readiness Check')) + '</h5><div id="guideLiveOnboardMount"></div></div>'
          : '')
        +     '</div>'
        +   '</section>'
        + '</div></div>';

      // Mount live onboarding card inside Module 1 if callback provided
      if (currentMod.id === 'quickstart' && typeof opts.renderLiveOnboarding === 'function') {
        const liveMount = container.querySelector('#guideLiveOnboardMount');
        if (liveMount) opts.renderLiveOnboarding(liveMount);
      }

      // Wire demo controller
      demoCtrl = createDemoController({
        stepCount: currentMod.demoSteps.length,
        reducedMotion,
        intervalMs: 3400,
        onChange: st => {
          const modalEl = typeof container.closest === 'function' ? container.closest('#modal') : null;
          if (container.isConnected === false || (modalEl && modalEl.classList && !modalEl.classList.contains('show'))) {
            destroyDemo();
            return;
          }
          renderStageAndCaption(currentMod, st);
        },
      });
      renderStageAndCaption(currentMod, demoCtrl.getState());

      // Keyboard ArrowUp / ArrowDown navigation on sidebar list
      const sidebarEl = container.querySelector('.guide-sidebar');
      if (sidebarEl && typeof sidebarEl.addEventListener === 'function') {
        sidebarEl.addEventListener('keydown', e => {
          if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
          if (!filtered.length) return;
          e.preventDefault();
          const curIdx = filtered.findIndex(m => m.id === selectedId);
          const nextIdx = (curIdx + (e.key === 'ArrowDown' ? 1 : -1) + filtered.length) % filtered.length;
          selectModule(filtered[nextIdx].id);
          const nextBtn = container.querySelector('[data-guide-mod="' + filtered[nextIdx].id + '"]');
          if (nextBtn && typeof nextBtn.focus === 'function') nextBtn.focus();
        });
      }

      // Pause auto-play while hovering stage so users can read calmly
      const stageEl = container.querySelector('#guideStage');
      if (stageEl) {
        stageEl.addEventListener('mouseenter', () => {
          if (demoCtrl && demoCtrl.getState().playing) demoCtrl.pause();
        });
      }

      const searchInput = container.querySelector('#guideSearchInput');
      if (searchInput) {
        searchInput.addEventListener('input', () => {
          searchQuery = searchInput.value;
          const pos = searchInput.selectionStart;
          renderAll();
          const nextInput = container.querySelector('#guideSearchInput');
          if (nextInput) {
            nextInput.focus();
            try { nextInput.setSelectionRange(pos, pos); } catch (e) {}
          }
        });
      }

      container.onclick = e => {
        const modBtn = e.target.closest('[data-guide-mod]');
        if (modBtn) {
          selectModule(modBtn.dataset.guideMod);
          return;
        }
        const stepBtn = e.target.closest('[data-demo-step-btn]');
        if (stepBtn && demoCtrl) {
          demoCtrl.goTo(Number(stepBtn.dataset.demoStepBtn));
          return;
        }
        const ctrlBtn = e.target.closest('[data-demo-ctrl]');
        if (ctrlBtn && demoCtrl) {
          const c = ctrlBtn.dataset.demoCtrl;
          if (c === 'prev') demoCtrl.prev();
          else if (c === 'next') demoCtrl.next();
          else if (c === 'toggle') demoCtrl.toggle();
          else if (c === 'replay') demoCtrl.replay();
          return;
        }
        const actBtn = e.target.closest('[data-guide-action]');
        if (!actBtn) return;
        const act = actBtn.dataset.guideAction;
        if (act === 'reset-progress') {
          progress = resetGuideProgress();
          renderAll();
        } else if (act === 'quick-tour') {
          startTour('quick', {
            lang,
            onCloseModal: opts.onCloseModal,
            onReturnToGuide: () => opts.openTab?.('tutorial'),
          });
        } else if (act === 'feature-tour') {
          startTour(currentMod.id, {
            lang,
            onCloseModal: opts.onCloseModal,
            onReturnToGuide: () => opts.openTab?.('tutorial'),
          });
        } else if (act === 'deep-action') {
          runDeepAction(currentMod.deepAction.id, opts);
        }
      };
    }

    renderAll();

    return {
      destroy() {
        destroyed = true;
        destroyDemo();
        container.onclick = null;
      },
    };
  }

  const api = {
    GUIDE_MODULES,
    QUICK_TOUR_STEPS,
    filterGuideModules,
    createDemoController,
    createSpotlightController,
    loadGuideProgress,
    saveGuideProgress,
    markModuleVisited,
    markTourCompleted,
    resetGuideProgress,
    renderDemoStageHtml,
    renderInSettings,
    startTour,
    stopTour,
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  root.anyGuideCenter = api;
})(typeof window !== 'undefined' ? window : globalThis);
