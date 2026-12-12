"""Host-wide application preferences shared by the desktop and CLI clients."""
from __future__ import annotations

import os
import threading
from typing import Any

from . import common

LOCK = threading.RLock()

DEFAULTS = {
    "global_instructions": "",
    "response_language": "auto",
    "default_room_mode": "discuss",
    "default_workdir": "",
    "approval_timeout_seconds": 90,
}
LANGUAGES = {"auto", "zh-CN", "en"}
MODES = {"discuss", "work"}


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


def validate(changes: dict) -> dict:
    if not isinstance(changes, dict) or set(changes) - set(DEFAULTS):
        raise AppSettingsError("包含不可修改的应用设置字段")
    out = {}
    if "global_instructions" in changes:
        value = changes["global_instructions"]
        if not isinstance(value, str) or "\x00" in value or len(value) > 4000:
            raise AppSettingsError("全局协作指令需为不超过 4000 字的文本")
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
        try:
            value = int(changes["approval_timeout_seconds"])
        except (TypeError, ValueError) as error:
            raise AppSettingsError("工具确认时限需为 30 到 600 秒") from error
        if not 30 <= value <= 600:
            raise AppSettingsError("工具确认时限需为 30 到 600 秒")
        out["approval_timeout_seconds"] = value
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
            elif key == "approval_timeout_seconds":
                try:
                    data[key] = max(30, min(600, int(value)))
                except (TypeError, ValueError):
                    pass
    return data


def save(changes: dict) -> dict:
    patch = validate(changes)
    with LOCK:
        data = load()
        data.update(patch)
        os.makedirs(common.LOG_DIR, exist_ok=True)
        common.write_json(_path(), data)
        return dict(data)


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
