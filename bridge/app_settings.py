"""Host-wide application preferences shared by the desktop and CLI clients."""
from __future__ import annotations

import os
import threading
from typing import Any

from . import common

LOCK = threading.RLock()

DEFAULTS: dict[str, Any] = {
    "global_instructions": "",
    "response_language": "auto",
    "default_room_mode": "discuss",
    "default_workdir": "",
    "approval_timeout_seconds": 90,
    "file_guard_auto_idle_minutes": 30,
    "file_claim_default_minutes": 30,
    "file_claim_max_minutes": 240,
    "non_git_work_policy": "warn",
    "invite_expiry_days": 7,
    "invite_default_post": True,
    "invite_default_trigger": False,
    "trash_retention_days": 0,
}
LANGUAGES = {"auto", "zh-CN", "en"}
MODES = {"discuss", "work"}
NON_GIT_POLICIES = {"warn", "block"}
NUMERIC_LIMITS = {
    "approval_timeout_seconds": (30, 600),
    "file_guard_auto_idle_minutes": (5, 240),
    "file_claim_default_minutes": (5, 720),
    "file_claim_max_minutes": (30, 720),
    "invite_expiry_days": (1, 30),
    "trash_retention_days": (0, 90),
}


class AppSettingsError(ValueError):
    pass


def _path() -> str:
    return os.path.join(common.LOG_DIR, "app_settings.json")


def _clean_path(value: Any) -> str:
    text = str(value or "").strip().strip('"')
    if not text:
        return ""
    path = os.path.normpath(os.path.expandvars(os.path.expanduser(text)))
    if not os.path.isabs(path):
        raise AppSettingsError("默认工作目录需要填写完整路径")
    if not os.path.isdir(path):
        raise AppSettingsError("默认工作目录不存在：" + path)
    return path


def _int_field(changes: dict, key: str, minimum: int, maximum: int, message: str) -> int:
    try:
        value = int(changes[key])
    except (TypeError, ValueError) as error:
        raise AppSettingsError(message) from error
    if not minimum <= value <= maximum:
        raise AppSettingsError(message)
    return value


def validate(changes: dict) -> dict:
    if not isinstance(changes, dict) or set(changes) - set(DEFAULTS):
        raise AppSettingsError("包含不可修改的应用设置字段")
    out: dict[str, Any] = {}
    if "global_instructions" in changes:
        value = changes["global_instructions"]
        if not isinstance(value, str) or "\x00" in value or len(value) > 4000:
            raise AppSettingsError("全局协作约定需为不超过 4000 字的文本")
        out["global_instructions"] = value.strip()
    if "response_language" in changes:
        value = str(changes["response_language"] or "auto")
        if value not in LANGUAGES:
            raise AppSettingsError("无效的回答语言")
        out["response_language"] = value
    if "default_room_mode" in changes:
        value = str(changes["default_room_mode"] or "discuss")
        if value not in MODES:
            raise AppSettingsError("无效的新会话默认模式")
        out["default_room_mode"] = value
    if "default_workdir" in changes:
        out["default_workdir"] = _clean_path(changes["default_workdir"])
    if "approval_timeout_seconds" in changes:
        out["approval_timeout_seconds"] = _int_field(changes, "approval_timeout_seconds", 30, 600, "工具确认时限需为 30 到 600 秒")
    if "file_guard_auto_idle_minutes" in changes:
        out["file_guard_auto_idle_minutes"] = _int_field(changes, "file_guard_auto_idle_minutes", 5, 240, "文件自动占用释放时间需为 5 到 240 分钟")
    if "file_claim_default_minutes" in changes:
        out["file_claim_default_minutes"] = _int_field(changes, "file_claim_default_minutes", 5, 720, "文件占用默认时长需为 5 到 720 分钟")
    if "file_claim_max_minutes" in changes:
        out["file_claim_max_minutes"] = _int_field(changes, "file_claim_max_minutes", 30, 720, "文件占用最长时长需为 30 到 720 分钟")
    if "non_git_work_policy" in changes:
        value = str(changes["non_git_work_policy"] or "warn")
        if value not in NON_GIT_POLICIES:
            raise AppSettingsError("无效的非 Git 目录执行策略")
        out["non_git_work_policy"] = value
    if "invite_expiry_days" in changes:
        out["invite_expiry_days"] = _int_field(changes, "invite_expiry_days", 1, 30, "邀请有效期需为 1 到 30 天")
    for key in ("invite_default_post", "invite_default_trigger"):
        if key in changes:
            if not isinstance(changes[key], bool):
                raise AppSettingsError("邀请默认权限需为布尔值")
            out[key] = changes[key]
    if "trash_retention_days" in changes:
        try:
            value = int(changes["trash_retention_days"])
        except (TypeError, ValueError) as error:
            raise AppSettingsError("回收站保留时间需为 0 到 90 天") from error
        if value != 0 and not 1 <= value <= 90:
            raise AppSettingsError("回收站保留时间需为 0 到 90 天；0 表示不自动清理")
        out["trash_retention_days"] = value
    return out


def load() -> dict:
    raw = common.read_json(_path(), {})
    if not isinstance(raw, dict):
        raw = {}
    data = dict(DEFAULTS)
    try:
        data.update(validate({key: raw[key] for key in DEFAULTS if key in raw}))
    except AppSettingsError:
        # A corrupt or manually edited file must not break the workbench.
        for key, value in raw.items():
            if key in ("global_instructions",) and isinstance(value, str) and len(value) <= 4000:
                data[key] = value.strip()
            elif key in ("response_language",) and value in LANGUAGES:
                data[key] = value
            elif key in ("default_room_mode",) and value in MODES:
                data[key] = value
            elif key == "non_git_work_policy" and value in NON_GIT_POLICIES:
                data[key] = value
            elif key in ("invite_default_post", "invite_default_trigger") and isinstance(value, bool):
                data[key] = value
            elif key in NUMERIC_LIMITS:
                minimum, maximum = NUMERIC_LIMITS[key]
                try:
                    data[key] = max(minimum, min(maximum, int(value)))
                except (TypeError, ValueError):
                    pass  # Expected: ignore corrupt numeric values and use safe defaults
    if data["file_claim_default_minutes"] > data["file_claim_max_minutes"]:
        data["file_claim_default_minutes"] = data["file_claim_max_minutes"]
    return data


def save(changes: dict) -> dict:
    patch = validate(changes)
    with LOCK:
        data = load()
        data.update(patch)
        if data["file_claim_default_minutes"] > data["file_claim_max_minutes"]:
            raise AppSettingsError("文件占用默认时长不能超过最长时长")
        os.makedirs(common.LOG_DIR, exist_ok=True)
        common.write_json(_path(), data)
        return dict(data)


def reset() -> dict:
    with LOCK:
        os.makedirs(common.LOG_DIR, exist_ok=True)
        common.write_json(_path(), dict(DEFAULTS))
        return dict(DEFAULTS)


def invite_defaults() -> dict:
    cfg = load()
    return {
        "expires_days": cfg["invite_expiry_days"],
        "permissions": {
            "read": True,
            "post": bool(cfg["invite_default_post"]),
            "trigger": bool(cfg["invite_default_trigger"]),
        },
    }


def get(key: str):
    return load().get(key, DEFAULTS.get(key))


def prompt_suffix() -> str:
    cfg = load()
    parts = []
    language = cfg.get("response_language")
    if language == "zh-CN":
        parts.append("除非用户另有要求，请优先使用简体中文回复。")
    elif language == "en":
        parts.append("Unless the user asks otherwise, reply primarily in English.")
    instructions = (cfg.get("global_instructions") or "").strip()
    if instructions:
        parts.append("用户为你的所有协作设置的全局偏好如下，除非与当前会话目标或更高优先级规则冲突，请持续遵守：\n" + instructions)
    return "\n".join(parts)
