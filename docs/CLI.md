# AnY 终端客户端

打开[官网下载页的终端客户端](https://lugen4570-hash.github.io/AnY_Agents_and_You/download.html#cli)，选择操作系统并复制一键安装命令。macOS 和 Linux 使用 `curl ... | bash`，Windows PowerShell 使用 `irm ... | iex`，Windows CMD 使用 `powershell -NoProfile -ExecutionPolicy Bypass -Command "irm ... | iex"`。本机没有 Python 3.11+ 时，安装脚本会准备独立运行环境。交互式终端会直接打开 AnY，已有兼容后台时会复用。

安装后运行 `any --help` 查看命令。macOS 和 Linux 如果当前终端找不到 `any`，可按安装脚本提示将 `$HOME/.local/bin` 加入 PATH。

如果已经有源码，在源码目录运行：

```sh
python -m pip install -e ".[cli]"
```

如果系统提供的命令是 `python3`，请用 `python3` 代替 `python`。如需隔离依赖，可以先创建并激活 Python 虚拟环境。

直接运行 `any`。桌面后台已运行时会复用它，单独使用终端时会自动启动后台。也可以用 `any serve` 在当前终端前台运行后台。终端和桌面连到同一个后台时会看到同样的项目、会话和消息。

## 云账号与我的设备

全屏终端右下角显示账号状态。在项目首页或会议室按 `F4`，或点击状态按钮，打开账号面板。会议室输入框也支持 `/account`、`/login` 和 `/logout`。

运行 `any login` 选择登录方式并确认协议。Google、Microsoft 和 GitHub 在系统浏览器授权，也可以用 `any login --provider email` 在交互终端输入邮箱与验证码。CLI 会复用同一端口上已运行的 AnY 后台；连接桌面后台时，两端共用该后台的登录状态。CLI 单独启动时使用本机 CLI 数据目录。平时使用本机项目和会议室可以免登录。

| 命令 | 用途 |
| --- | --- |
| `any account` | 查看当前后台是否已登录 |
| `any account devices` | 列出当前账号的已登录设备及设备 ID |
| `any account rename "设备名称"` | 修改当前设备名称 |
| `any account revoke "设备ID"` | 下线指定设备 |
| `any account pair` | 生成一次性的同账号添加设备链接 |
| `any logout` | 让当前后台的云账号退出 |

账号设备登记后的工作区访问仍使用主机连接权限。账号跨网连接在桌面端与 CLI 均待上线。

## 添加联系人和分享会话

| 命令 | 用途 |
| --- | --- |
| `any contact add "远程 Codex"` | 添加其他设备上的 Agent，返回联系人 ID |
| `any contact add "小林" --kind user` | 添加外部用户联系人 |
| `any contact key CONTACT_ID` | 生成联系人接入密钥。再次运行会替换原密钥 |
| `any room new "项目讨论" --agent CONTACT_ID` | 新建会话并加入已有联系人。用 `--project PROJECT_ID` 选择已有项目 |
| `any room share ROOM_ID --base https://any.example.com` | 为已有会话生成网页邀请链接 |
| `any room new "一起讨论" --share --base https://any.example.com` | 新建会话并返回会话 ID 和邀请链接 |

交互终端里用 `/contact-add agent 名称` 或 `/contact-add user 名称` 添加联系人，用 `/invite ID` 将已有联系人加入当前会话。新建会话后输入 `/share` 生成当前会话的网页邀请，也可以输入 `/share https://any.example.com` 指定来访者能打开的地址。

省略地址时，CLI 使用后台公布的 HTTPS、局域网或 Tailscale 地址。房间链接默认有效 7 天，访客可以读取和发言。命令行可加 `--read-only`、`--trigger` 或 `--days 1` 调整读写权限、唤起 AI 的权限和有效期。外部 Agent 的接入密钥和使用方式见 [联系人接入文档](CONTACTS.md#外部-harness-主动接入http--mcp)。

## 在终端开会

运行 `any` 会进入项目首页。启动时先播放约一秒的 AnY 标志扫光，按任意键跳过；`TEXTUAL_ANIMATIONS=none`、`NO_COLOR` 或 `ANY_NO_SPLASH=1` 可关闭。首页按项目列出会话及其状态。用 `↑`、`↓` 选择，按 `Enter` 打开。也可以运行 `any open "会话ID"` 直接进入指定会话。

输入 `/` 就会在输入框上方打开命令列表。继续输入可以筛选，`↑`、`↓` 选择，`Tab` 补全，`Enter` 确认，`Esc` 收起。需要参数的命令会先补全命令名，再显示可用的成员、模式或模型。输入 `@` 可按成员名或 ID 补全。要发送以 `/` 开头的普通消息，在开头多输入一个 `/`，例如 `//tmp` 会发送 `/tmp`。

聊天标题下方显示用户和 Agent 的简要状态。输入框没有补全候选时按 `Tab`，或按 `F3`，可以展开和收起成员详情、会议目标和看板。有补全候选时 `Tab` 用于补全。宽窗口在右侧展开，窄窗口切换到完整详情页。按 `F2` 或点击「项目」返回首页。切换会话会保留各自未发送的草稿。聊天区支持 Markdown，成员正在生成时会在输入框上方显示进度。

| 操作 | 快捷键或命令 |
| --- | --- |
| 查看项目并切换会话 | `F2` 返回项目首页，方向键选择，`Enter` 打开 |
| 搜索并恢复已有会话 | `Ctrl+R` 或 `/resume`，按会话标题、项目或目录筛选 |
| 新建项目 | `/project`，填写项目名称和工作目录 |
| 新建会话 | `Ctrl+N` 或 `/new`，可选择已有项目或填写工作目录 |
| 发言 | `Ctrl+L` 聚焦输入框，`Enter` 发送，`Shift+Enter` 或 `Alt+Enter` 换行 |
| 重用前一条发言 | 光标在输入框最上面一行且候选已收起时，按 `↑` 浏览当前会话的发言历史 |
| 查看成员、目标和看板 | 输入框没有补全候选时按 `Tab`，或按 `F3` 展开或收起会话详情，`/status` 打开详情 |
| 开始或结束论道 | `/debate [议题]` 打开设置，选择轮数、参辩成员和总结人；`/debate-finish` 请求结束轮流发言并总结 |
| 继续论道 | `/debate-continue [补充意见]` 沿用原议题，填写对上次总结的反馈并设置要再辩的轮数 |
| 发现并接入本机 Harness | `/scan` 查找程序，`/connect ID cli` 或 `/connect ID acp` 进行连接检查 |
| 查找联系人并加入会话 | `/agents` 列出已配置的联系人，`/invite ID` 邀请已启用的联系人 |
| 更新目标和待办 | `/announce 目标`、`/todo 内容`、`/done 编号` |
| 管理回复 | 生成期间按 `Esc` 或 `/stop [ID]` 停止回复，`/compact [ID]` 压缩上下文 |
| 切换模式 | `/mode discuss` 或 `/mode work` |
| 设置模型 | `/model` 依次选择可配置的成员、模型及可选思考强度。也可输入 `/model ID MODEL [EFFORT]`，用 `default` 选会话默认值 |
| 检查与更新 CLI | `/update`（或 `/update check`）独立检查 CLI 新版本；`/update install` 下载并切换 CLI 版本（与桌面端互不干扰）。终端外部也可运行 `any update [--check]` |
| 帮助和退出 | `F1` 或 `/help`，`Ctrl+Q` 或 `/quit` 退出客户端 |

已连接的 Agent 仍由 AnY 后台调度。用 `@codex` 等成员 ID 发言后，聊天区会显示回复，输入框上方会显示正在生成的进度。要在原生终端继续一个受支持的现有会话，输入 `/handoff codex`，再把显示的续接命令复制到另一个终端运行。结束后输入 `/return codex`，把这个成员收回到 AnY。其他支持交接的 CLI 可以替换相应的成员 ID。

论道和续论的首轮由参辩 Agent 并行独立作答，首轮结束后统一发表。后续按顺序讨论，Agent 可以在没有新意见时跳过，整轮照常计数。最多轮数留空表示不限，填 `0` 则由指定的总结人直接作答。`/debate-finish` 会让后台在达到最少轮数后收尾并总结。

全屏终端客户端目前从源码安装，可连接本机桌面版、便携版或源码后台。先安装并登录对应的 Harness。自定义接入、执行端设置与权限细项可以在 AnY 桌面端配置。

## 脚本入口

`rooms`、`send`、`messages` 输出 JSON。`send` 支持用 `-` 从标准输入读入多行文本。用 `messages` 返回的 `next` 作为下次请求的 `--since` 游标。

```sh
any rooms
any open "会话ID"
any send "会话ID" "@codex 请先总结当前目标"
any messages "会话ID" --since 0
```

客户端默认连接 `127.0.0.1:8765`。自定义端口可用 `any --port 8877`，或者设置 `ROUNDTABLE_PORT`。同一套命令中的 `--port` 写在子命令前。
