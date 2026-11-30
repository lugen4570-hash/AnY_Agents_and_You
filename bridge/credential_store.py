"""Store model credentials in the current OS user's password vault."""

import ctypes
import re
import subprocess
import sys

_SERVICE = b"org.any.model-api"
_NOT_FOUND = -25300  # errSecItemNotFound


def access(operation: str, reference: str, value: bytes = b"") -> bytes:
    if not re.fullmatch(r"[0-9a-f]{32}", reference):
        raise ValueError("API Key 的凭据引用格式不正确")
    if sys.platform == "darwin":
        try:
            return _keychain(operation, reference.encode("ascii"), value)
        except OSError:
            raise ValueError("无法访问 macOS 钥匙串，请解锁登录钥匙串后重试") from None
    if sys.platform.startswith("linux"):
        return _secret_service(operation, reference, value)
    raise ValueError("当前系统没有支持的凭据库，无法保存 API Key")


def _secret_service(operation: str, reference: str, value: bytes) -> bytes:
    commands = {"store": ["store", "--label=AnY model API key"], "get": ["lookup"], "delete": ["clear"]}
    cmd = ["secret-tool", *commands[operation], "service", _SERVICE.decode("ascii"), "id", reference]
    try:
        process = subprocess.run(cmd, input=value, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("无法访问 Linux 凭据库，请安装 secret-tool 并解锁 Secret Service 后重试") from None
    if process.returncode:
        raise ValueError("无法访问 Linux 凭据库中的 API Key，请检查 Secret Service 并重试")
    return process.stdout


def _keychain(operation: str, account: bytes, value: bytes) -> bytes:
    sec = ctypes.CDLL("/System/Library/Frameworks/Security.framework/Security")
    pointer = ctypes.c_void_p
    length = ctypes.c_uint32
    chars = ctypes.c_char_p
    identity = (None, len(_SERVICE), _SERVICE, len(account), account)
    identity_types = (pointer, length, chars, length, chars)
    if operation == "store":
        add = sec.SecKeychainAddGenericPassword
        add.argtypes = [*identity_types, length, chars, ctypes.POINTER(pointer)]
        add.restype = ctypes.c_int32
        _check_keychain(add(*identity, len(value), value, None))
        return b""

    find = sec.SecKeychainFindGenericPassword
    find.argtypes = [*identity_types, ctypes.POINTER(length), ctypes.POINTER(pointer), ctypes.POINTER(pointer)]
    find.restype = ctypes.c_int32
    if operation == "delete":
        item = pointer()
        status = find(*identity, None, None, ctypes.byref(item))
        if status == _NOT_FOUND:
            return b""
        _check_keychain(status)
        core = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        core.CFRelease.argtypes = [pointer]
        core.CFRelease.restype = None
        delete = sec.SecKeychainItemDelete
        delete.argtypes = [pointer]
        delete.restype = ctypes.c_int32
        try:
            _check_keychain(delete(item))
        finally:
            core.CFRelease(item)
        return b""

    size, data = length(), pointer()
    _check_keychain(find(*identity, ctypes.byref(size), ctypes.byref(data), None))
    free = sec.SecKeychainItemFreeContent
    free.argtypes = [pointer, pointer]
    free.restype = ctypes.c_int32
    try:
        return ctypes.string_at(data, size.value)
    finally:
        free(None, data)


def _check_keychain(status: int) -> None:
    if status:
        raise ValueError("无法访问 macOS 钥匙串中的 API Key，请解锁登录钥匙串或重新填写密钥")
