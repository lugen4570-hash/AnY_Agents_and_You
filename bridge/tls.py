"""HTTPS/TLS certificate resolution and server socket wrapping (stdlib + Tailscale CLI)."""
from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import subprocess
import time
from pathlib import Path
from typing import Any

from . import common, pal

_CERT_DOMAIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
_CERT_REFRESH_AGE_SECONDS = 7 * 24 * 3600


def _certs_dir() -> Path:
    return Path(common.LOG_DIR) / "certs"


def _tailscale_exe() -> str | None:
    return pal.tailscale_command_path(which=shutil.which, isfile=os.path.isfile, windows=(os.name == "nt"))


def _run_tailscale(args: list[str], timeout: float = 2.0) -> subprocess.CompletedProcess[bytes] | None:
    exe = _tailscale_exe()
    if not exe:
        return None
    try:
        return subprocess.run(
            [exe, *args],
            capture_output=True,
            timeout=timeout,
            **common.NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def build_server_context(certfile: str | os.PathLike[str], keyfile: str | os.PathLike[str]) -> ssl.SSLContext:
    """Create a TLS 1.2+ server SSLContext from PEM cert and private key files."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certfile=os.fspath(certfile), keyfile=os.fspath(keyfile))
    return ctx


def _is_loadable(certfile: Path, keyfile: Path) -> bool:
    if not certfile.is_file() or not keyfile.is_file():
        return False
    try:
        build_server_context(certfile, keyfile)
        return True
    except (OSError, ssl.SSLError):
        return False


def explicit_cert_pair() -> tuple[str, str] | None:
    """Return user-supplied TLS cert/key paths from env or <LOG_DIR>/certs/server.{crt,key}."""
    env_cert = (os.environ.get("ROUNDTABLE_TLS_CERT") or os.environ.get("ANY_TLS_CERT") or "").strip()
    env_key = (os.environ.get("ROUNDTABLE_TLS_KEY") or os.environ.get("ANY_TLS_KEY") or "").strip()
    if env_cert and env_key:
        c_path, k_path = Path(env_cert), Path(env_key)
        if _is_loadable(c_path, k_path):
            return str(c_path), str(k_path)
        return None
    default_cert = _certs_dir() / "server.crt"
    default_key = _certs_dir() / "server.key"
    if _is_loadable(default_cert, default_key):
        return str(default_cert), str(default_key)
    return None


def parse_tailscale_status(raw: bytes, serve_raw: bytes | None = None, local_port: int | None = None) -> dict[str, Any]:
    """Parse `tailscale status --json` and optional `tailscale serve status --json` payloads."""
    out: dict[str, Any] = {"ips": [], "cert_domain": None, "serve_url": None}
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return out
    if not isinstance(data, dict):
        return out
    self_node = data.get("Self")
    if isinstance(self_node, dict):
        ips = self_node.get("TailscaleIPs")
        if isinstance(ips, list):
            out["ips"] = [str(ip).strip() for ip in ips if isinstance(ip, str) and ip.strip()]
    cert_domains = data.get("CertDomains")
    if isinstance(cert_domains, list):
        for cand in cert_domains:
            if isinstance(cand, str):
                cleaned = cand.strip().rstrip(".")
                if _CERT_DOMAIN_RE.match(cleaned):
                    out["cert_domain"] = cleaned
                    break
    if out["cert_domain"] and serve_raw and local_port:
        try:
            serve_data = json.loads(serve_raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            serve_data = None
        if isinstance(serve_data, dict):
            web_map = serve_data.get("Web")
            if isinstance(web_map, dict):
                prefixes = {f"http://127.0.0.1:{local_port}", f"http://localhost:{local_port}"}
                for host_port, entry in web_map.items():
                    if not isinstance(host_port, str) or not isinstance(entry, dict):
                        continue
                    host, _, port = host_port.partition(":")
                    if host.rstrip(".") != out["cert_domain"] or port not in ("", "443"):
                        continue
                    handlers = entry.get("Handlers")
                    if not isinstance(handlers, dict):
                        continue
                    root_handler = handlers.get("/")
                    if isinstance(root_handler, dict) and str(root_handler.get("Proxy") or "").rstrip("/") in prefixes:
                        out["serve_url"] = f"https://{out['cert_domain']}"
                        break
    return out


def tailscale_https_status(local_port: int | None = None) -> dict[str, Any]:
    """Inspect local Tailscale HTTPS certificate domain and active Serve proxy."""
    status_res = _run_tailscale(["status", "--json"], timeout=2.0)
    if status_res is None or status_res.returncode:
        return {"ips": [], "cert_domain": None, "serve_url": None}
    serve_res = _run_tailscale(["serve", "status", "--json"], timeout=2.0) if local_port else None
    serve_raw = serve_res.stdout if (serve_res is not None and not serve_res.returncode) else None
    return parse_tailscale_status(status_res.stdout, serve_raw, local_port=local_port)


def ensure_tailscale_cert(domain: str, cert_dir: Path | None = None) -> tuple[str, str] | None:
    """Ensure a valid Tailscale Let's Encrypt certificate and key exist for `domain`."""
    clean = str(domain or "").strip().rstrip(".")
    if not _CERT_DOMAIN_RE.match(clean):
        return None
    target_dir = cert_dir or _certs_dir()
    crt_path = target_dir / "tailscale.crt"
    key_path = target_dir / "tailscale.key"
    if _is_loadable(crt_path, key_path):
        try:
            age = time.time() - crt_path.stat().st_mtime
            if age < _CERT_REFRESH_AGE_SECONDS:
                return str(crt_path), str(key_path)
        except OSError:   # Expected: best-effort cleanup/probe; failure safely falls back.
            pass
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return (str(crt_path), str(key_path)) if _is_loadable(crt_path, key_path) else None
    tmp_crt = target_dir / f"tailscale.{os.getpid()}.crt.tmp"
    tmp_key = target_dir / f"tailscale.{os.getpid()}.key.tmp"
    try:
        res = _run_tailscale(
            ["cert", "--min-validity", "168h", "--cert-file", str(tmp_crt), "--key-file", str(tmp_key), clean],
            timeout=15.0,
        )
        if res is not None and res.returncode == 0 and _is_loadable(tmp_crt, tmp_key):
            os.replace(tmp_crt, crt_path)
            os.replace(tmp_key, key_path)
            return str(crt_path), str(key_path)
    finally:
        for p in (tmp_crt, tmp_key):
            try:
                p.unlink(missing_ok=True)
            except OSError:   # Expected: best-effort cleanup/probe; failure safely falls back.
                pass
    return (str(crt_path), str(key_path)) if _is_loadable(crt_path, key_path) else None
