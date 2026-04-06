#!/usr/bin/env bash
# Verify container image signature with cosign
set -euo pipefail
IMAGE="${1:-}"
if [ -z "$IMAGE" ]; then
  echo "Usage: $0 <image-ref>"
  exit 2
fi

if ! command -v cosign >/dev/null 2>&1; then
  echo "cosign not installed. Install from https://docs.sigstore.dev/cosign/ ?" >&2
  exit 2
fi

# Verify using keyless or public key. Use COSIGN_PUBLIC_KEY env var if set.
if [ -n "${COSIGN_PUBLIC_KEY:-}" ]; then
  cosign verify --key "$COSIGN_PUBLIC_KEY" "$IMAGE"
else
  # Keyless verification (requires transparency log)
  cosign verify "$IMAGE"
fi