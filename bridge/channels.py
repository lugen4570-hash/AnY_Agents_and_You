# -*- coding: utf-8 -*-
r"""执行通道：联系人调用 Harness 走的那条实际路径。

Channel 是稳定的执行路径身份。同一个联系人可以同时拥有多条通道
（比如 claude 的 CLI 直连和桌面接管）；会议里的执行端选择落到 channel id，
旧 cli/desktop/member/http endpoint 视图由 compat_endpoint() 派生，只做兼容。

    cli      本机 CLI 直连子进程（driver cli / claude / codex 在本地起进程）
    acp      ACP app-server，长驻 JSON-RPC
    desktop  桌面原生会话接管（验证过的待命 worker 续接同一条原生会话）
    member   远程成员连接端
    bridge   any-harness-bridge/1 本机 Harness 桥
    http     自建 HTTP 服务 / 直连模型协议

注意 endpoint 一词在代码里有两个意思：联系人 spec 里的 endpoint 是服务地址（URL）；
execution 绑定里的 endpoint 是执行端兼容视图。这里管的是后者，与服务地址无关。
"""
from . import registry

CLI = "cli"
ACP = "acp"
DESKTOP = "desktop"
MEMBER = "member"
BRIDGE = "bridge"
HTTP = "http"

ALL = (CLI, ACP, DESKTOP, MEMBER, BRIDGE, HTTP)

# 单通道 driver：通道身份由 driver 静态决定，绑定行里没有选择余地。
# claude / codex 不在此列——它们有 cli 与 desktop 两条通道，靠绑定行解析。
DRIVER_STATIC = {
    "cli": CLI,
    "acp": ACP,
    "http": HTTP,
    "bridge": BRIDGE,
    "external": MEMBER,
}

# 旧 endpoint 兼容视图：acp 以前被笼统算作 cli，bridge 以前被笼统算作 http。
COMPAT_ENDPOINT = {
    CLI: "cli",
    ACP: "cli",
    DESKTOP: "desktop",
    MEMBER: "member",
    BRIDGE: "http",
    HTTP: "http",
}

# 执行发生在宿主机直接控制之外的通道：文件护栏、git 快照、后台任务剥离都不适用。
REMOTE = frozenset({DESKTOP, MEMBER})

# 通道在界面上的称呼。
LABELS = {
    CLI: "CLI 直连",
    ACP: "ACP 应用服务",
    DESKTOP: "桌面",
    MEMBER: "外部成员",
    BRIDGE: "Harness 桥接",
    HTTP: "HTTP 服务",
}


def _spec(pid):
    return registry.get(pid) or {}


def catalog(pid):
    """联系人可用的执行通道 id 列表。人工联系人没有执行通道。

    claude / codex 有 cli 与 desktop 两条：desktop 是潜在通道，
    激活要走 execution 的验证接管流程；这里只描述能力，不代表已就绪。
    """
    spec = _spec(pid)
    if spec.get("kind") == "user":
        return []
    driver = spec.get("driver") or ""
    if driver in ("claude", "codex"):
        return [CLI, DESKTOP]
    fixed = DRIVER_STATIC.get(driver)
    return [fixed] if fixed else []


def static(pid):
    """单通道 driver 的固定通道 id；多通道（claude/codex）或未知联系人返回 ""。"""
    spec = _spec(pid)
    if spec.get("kind") == "user":
        return ""
    return DRIVER_STATIC.get(spec.get("driver") or "", "")


def resolve(pid, endpoint):
    """由绑定行里存的执行端值解析 channel id。

    单通道 driver 永远解析到它的固定通道——绑定行对这些联系人没有选择权。
    claude / codex 按行的 endpoint 值在 cli / desktop 之间取，缺省 cli。
    """
    fixed = static(pid)
    if fixed:
        return fixed
    return DESKTOP if endpoint == DESKTOP else CLI


def compat_endpoint(channel):
    """channel id 的旧 endpoint 兼容视图。"""
    return COMPAT_ENDPOINT.get(channel, channel)


def remote(channel):
    """执行是否发生在宿主机直接控制之外（设备/文件护栏不适用）。"""
    return channel in REMOTE


def native_shared(pid, channel):
    """这条通道是否续接联系人 Harness 的同一条原生会话。"""
    return bool((_spec(pid).get("driver") or "") in ("claude", "codex") and channel in (CLI, DESKTOP))


def model_write_blocked(channel):
    """这条通道是否没有模型/effort 写入接口（桌面原生会话只能读不能写）。"""
    return channel == DESKTOP


def label(channel):
    return LABELS.get(channel, channel)
