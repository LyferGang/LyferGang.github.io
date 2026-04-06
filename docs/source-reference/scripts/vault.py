#!/usr/bin/env python3
"""
Bot-Wave Encrypted Secrets Vault
Keys never touch disk in plaintext after initial setup.
Uses GPG symmetric encryption (AES-256).

Usage:
    python3 vault.py --init              # Create vault from current .env
    python3 vault.py --get KEY_NAME      # Get a specific key
    python3 vault.py --list              # List all key names

As a library:
    from vault import load_vault
    secrets = load_vault()
    stripe_key = secrets['STRIPE_SECRET_KEY']
"""

import os
import sys
import json
import subprocess
import getpass
from pathlib import Path

VAULT_FILE = Path.home() / ".openclaw" / ".vault.gpg"

VAULTED_KEYS = frozenset({
    "STRIPE_SECRET_KEY", "STRIPE_PUBLISHABLE_KEY", "STRIPE_WEBHOOK_SECRET",
    "GITHUB_TOKEN",
    "REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USERNAME", "REDDIT_PASSWORD",
    "TWITTER_CONSUMER_KEY", "TWITTER_CONSUMER_SECRET",
    "TWITTER_ACCESS_TOKEN", "TWITTER_ACCESS_TOKEN_SECRET",
    "BRAVE_API_KEY",
})


def _passphrase():
    pp = os.environ.get("OPENCLAW_VAULT_PASS")
    return pp if pp else getpass.getpass("Vault passphrase: ")


def encrypt_vault(data: dict, passphrase: str):
    proc = subprocess.run(
        ["gpg", "--batch", "--yes", "--passphrase", passphrase,
         "--symmetric", "--cipher-algo", "AES256",
         "--output", str(VAULT_FILE), "-"],
        input=json.dumps(data, indent=2).encode(),
        capture_output=True,
    )
    if proc.returncode != 0:
        print(f"Encryption failed: {proc.stderr.decode()}", file=sys.stderr)
        sys.exit(1)
    os.chmod(str(VAULT_FILE), 0o600)


def decrypt_vault(passphrase: str) -> dict:
    if not VAULT_FILE.exists():
        print("No vault found. Run --init first.", file=sys.stderr)
        sys.exit(1)
    proc = subprocess.run(
        ["gpg", "--batch", "--yes", "--passphrase", passphrase,
         "--decrypt", str(VAULT_FILE)],
        capture_output=True,
    )
    if proc.returncode != 0:
        print(f"Decryption failed: {proc.stderr.decode()}", file=sys.stderr)
        sys.exit(1)
    return json.loads(proc.stdout.decode())


def load_vault(passphrase: str = None) -> dict:
    if passphrase is None:
        passphrase = os.environ.get("OPENCLAW_VAULT_PASS", "")
        if not passphrase:
            passphrase = getpass.getpass("Vault passphrase: ")
    return decrypt_vault(passphrase)


def init_vault():
    print("=== Bot-Wave Secrets Vault Setup ===")
    passphrase = getpass.getpass("Create vault passphrase: ")
    confirm = getpass.getpass("Confirm passphrase: ")
    if passphrase != confirm:
        print("Passphrases don't match.", file=sys.stderr)
        sys.exit(1)

    env_file = Path.home() / ".openclaw" / ".env"
    secrets = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k in VAULTED_KEYS and v:
                    secrets[k] = v

    encrypt_vault(secrets, passphrase)
    print(f"\n{len(secrets)} keys encrypted to {VAULT_FILE}")
    print("Remove these keys from .env now.")
    print("Set OPENCLAW_VAULT_PASS env var for non-interactive access.")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Bot-Wave Encrypted Secrets Vault")
    p.add_argument("--init", action="store_true", help="Initialize vault from .env")
    p.add_argument("--get", metavar="KEY", help="Get a specific key")
    p.add_argument("--list", action="store_true", help="List all key names")
    a = p.parse_args()

    if a.init:
        init_vault()
    elif a.get:
        pp = _passphrase()
        print(decrypt_vault(pp).get(a.get, ""))
    elif a.list:
        pp = _passphrase()
        for k in sorted(decrypt_vault(pp)):
            print(f"  {k}")
    else:
        p.print_help()
