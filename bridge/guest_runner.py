"""Run guest discussion in a fresh offline Linux container with text-only I/O."""

import re
import secrets
import shutil
import subprocess
import threading
import time

from . import devices

IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}\Z")
MAX_REPLY = 48 * 1024
TIMEOUT = 120


def configured(pid: str) -> dict[str, str] | None:
    image = devices.discussion_image(pid)
    docker = shutil.which("docker") if image else None
    if docker and IMAGE_ID.fullmatch(image):
        return {"image": image, "docker": docker}
    return None


def configure(pid, image):
    if image == "":
        devices.set_discussion_image(pid, "")
        return
    if not isinstance(image, str) or not IMAGE_ID.fullmatch(image):
        raise ValueError("请输入本机 Docker 镜像的完整 sha256 ID")
    docker = shutil.which("docker")
    if not docker:
        raise ValueError("执行电脑未安装 Docker CLI")
    try:
        inspected = subprocess.run([docker, "--context", "default", "image", "inspect", "--format",
                                    "{{.Id}} {{.Os}}", image], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError("无法核对执行电脑上的本地 Docker 镜像") from error
    if inspected.returncode or inspected.stdout.strip() != image + " linux":
        raise ValueError("请在执行电脑安装指定的 Linux 讨论镜像")
    devices.set_discussion_image(pid, image)


def discuss(runner, question, cancelled, *, work=False):
    if not runner or cancelled():
        return ""
    prefix = [runner["docker"], "--context", "default"]
    name = "any-guest-" + secrets.token_hex(16)
    command = [*prefix, "run", "--rm", "--name", name, "--pull", "never", "--network", "none",
               "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges=true",
               "--user", "65534:65534", "--pids-limit", "96", "--memory", "2g", "--cpus", "1.5",
               "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,mode=1777,size=64m", "--log-driver", "none", "-i"]
    if work:
        command += ["--workdir", "/tmp", "--env", "ANY_TASK_MODE=work"]
    command.append(runner["image"])
    output = bytearray()
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        def read_reply():
            assert process.stdout is not None
            output.extend(process.stdout.read(MAX_REPLY + 1))

        def send_question():
            assert process.stdin is not None
            try:
                with process.stdin:
                    process.stdin.write(question.encode("utf-8")[:16 * 1024])
            except OSError:
                # Expected: container stdin may close early if the process exits or is cancelled.
                pass

        reader = threading.Thread(target=read_reply, daemon=True)
        writer = threading.Thread(target=send_question, daemon=True)
        reader.start()
        writer.start()
        try:
            deadline = time.monotonic() + TIMEOUT
            while process.poll() is None and len(output) <= MAX_REPLY and time.monotonic() < deadline:
                if cancelled():
                    return ""
                reader.join(0.1)
                if not reader.is_alive():
                    time.sleep(0.05)
            if process.poll() != 0 or cancelled():
                return ""
            reader.join(1)
            if not reader.is_alive() and len(output) <= MAX_REPLY:
                return output.decode("utf-8", errors="replace").strip()
            return ""
        finally:
            if process.poll() is None:
                process.kill()
                try:
                    subprocess.run([*prefix, "rm", "-f", name], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=8)
                except (OSError, subprocess.TimeoutExpired):
                    # Expected: best-effort container cleanup after kill; container may already be gone.
                    pass
            writer.join(1)
            reader.join(1)
