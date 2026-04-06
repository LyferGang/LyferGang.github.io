#!/usr/bin/env python3
"""
preflight.py — strict zero-trust preflight:
 - confirm a Tailscale address is present (100.64.0.0/10)
 - ensure .env exists and required keys are set
 - validate OLLAMA_HOST resolves to a private/local address and is reachable
Exit codes:
 0 = ok
 1 = user / env error
 2 = network / connectivity error
"""

from __future__ import annotations
import os
import re
import sys
import socket
import subprocess
import time
import json
import urllib.parse
import http.client
import ipaddress

REQUIRED_KEYS = ("OLLAMA_HOST", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")
ENV_FILE = ".env"
IP_CMD = ("ip", "-4", "addr")

def fatal(msg: str, code: int = 1) -> None:
    print(f"[FAIL] {msg}", file=sys.stderr)
    sys.exit(code)

def ok(msg: str) -> None:
    print(f"[OK] {msg}", file=sys.stderr)

def check_tailscale_interface() -> None:
    """Check for any IPv4 address in 100.64.0.0/10"""
    try:
        out = subprocess.check_output(IP_CMD, stderr=subprocess.DEVNULL, text=True)
    except FileNotFoundError:
        # fallback to ifconfig if ip not present
        try:
            out = subprocess.check_output(["ifconfig"], stderr=subprocess.DEVNULL, text=True)
        except Exception as e:
            fatal("Neither 'ip' nor 'ifconfig' available to inspect interfaces.", 2)
    except subprocess.CalledProcessError:
        fatal("failed to run 'ip' to inspect network interfaces", 2)

    # look for inet 100.x.x.x
    m = re.search(r"\binet (100\.\d{1,3}\.\d{1,3}\.\d{1,3})/\d+", out)
    if not m:
        fatal("No Tailscale (100.x.x.x) IPv4 address found. Tailscale must be active.", 2)
    ip = m.group(1)
    try:
        ipaddr = ipaddress.IPv4Address(ip)
        # verify it falls in 100.64.0.0/10
        if ipaddr not in ipaddress.IPv4Network("100.64.0.0/10"):
            fatal(f"Found 100.* address ({ip}) but not inside 100.64.0.0/10", 2)
    except Exception:
        fatal(f"Invalid IP detected: {ip}", 2)
    ok(f"Tailscale address present: {ip}")

def load_env_file(path: str = ENV_FILE) -> dict:
    if not os.path.isfile(path):
        fatal(f"{path} missing in current directory", 1)
    data = {}
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            data[k] = v
            # don't overwrite existing env values
            if k not in os.environ:
                os.environ[k] = v
    ok(f"Loaded {path} (keys: {', '.join(sorted(data.keys()))})")
    return data

def check_required_keys(env: dict) -> None:
    missing = [k for k in REQUIRED_KEYS if not os.environ.get(k)]
    if missing:
        fatal(f"Missing required env keys: {', '.join(missing)}", 1)
    # Do not print secrets. Only lengths.
    redacted = {k: ("<set>" if os.environ.get(k) else "<unset>") for k in REQUIRED_KEYS}
    ok("Required env keys present: " + ", ".join([f"{k}={redacted[k]}" for k in REQUIRED_KEYS]))

def parse_ollama_host(raw: str) -> tuple[str,int,str]:
    # Accept http[s]://host[:port] or host:port or plain host
    parsed = urllib.parse.urlparse(raw if "://" in raw else "http://" + raw)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 11434)
    scheme = parsed.scheme or "http"
    if not host:
        fatal(f"Cannot parse OLLAMA_HOST: {raw}", 1)
    return host, port, scheme

def is_private_address(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
        return (ip.is_private or ip.is_loopback or ip.is_reserved
                or ip in ipaddress.IPv4Network("100.64.0.0/10"))
    except Exception:
        return False

def resolve_host(host: str) -> str:
    try:
        infos = socket.getaddrinfo(host, None, family=socket.AF_INET)
        if not infos:
            fatal(f"DNS lookup of {host} returned no IPv4 addresses", 2)
        # pick first
        addr = infos[0][4][0]
        return addr
    except socket.gaierror:
        fatal(f"Failed to resolve host: {host}", 2)

def check_ollama_reachable(ollama_raw: str, timeout: float = 3.0) -> None:
    host, port, scheme = parse_ollama_host(ollama_raw)
    addr = resolve_host(host)
    if not is_private_address(addr):
        fatal(f"Resolved OLLAMA_HOST ({host} -> {addr}) is not private/local. Zero-Trust requires a private endpoint.", 2)
    ok(f"OLLAMA_HOST resolves to private address: {host} -> {addr}")

    # TCP connect
    try:
        with socket.create_connection((addr, port), timeout=timeout):
            ok(f"TCP connection to OLLAMA_HOST {addr}:{port} succeeded")
    except Exception as e:
        fatal(f"TCP connection to OLLAMA_HOST {addr}:{port} failed: {e}", 2)

    # Try a light HTTP request (if scheme is http/https)
    if scheme in ("http", "https"):
        try:
            conn_cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
            conn = conn_cls(host, port, timeout=timeout)
            # Minimal, non-auth GET
            conn.request("GET", "/v1/models", headers={"User-Agent": "preflight/1.0"})
            resp = conn.getresponse()
            # Accept 200, 401 or 403 as "reachable" (service answered). 404 also acceptable.
            if resp.status in (200, 401, 403, 404):
                ok(f"Ollama HTTP check returned {resp.status} {resp.reason}")
            else:
                fatal(f"Ollama HTTP check returned unexpected status {resp.status}", 2)
        except Exception as e:
            fatal(f"Ollama HTTP probe failed: {e}", 2)

def main() -> None:
    try:
        # 1) Tailscale
        check_tailscale_interface()

        # 2) Load .env
        env = load_env_file(ENV_FILE)
        check_required_keys(env)

        # 3) Ollama connectivity and privacy
        ollama_raw = os.environ.get("OLLAMA_HOST", "")
        check_ollama_reachable(ollama_raw)

    except SystemExit:
        raise
    except Exception as e:
        fatal(f"Unexpected error during preflight: {e}", 2)

    print("\n[READY] Preflight checks passed. Manifold pressurized. Proceeding.\n")
    sys.exit(0)

if __name__ == "__main__":
    main()