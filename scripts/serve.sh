#!/bin/sh
# Foreground, loopback-only benchmark server. Run from the repository root.
set -eu
: "${MODEL:?Set MODEL to the path of a GGUF model}"
umask 077
mkdir -p .local
keyfile=${GLYPHWIRE_KEY_FILE:-.local/bench.key}
if [ ! -e "$keyfile" ]; then
    python3 -c 'import secrets, sys
with open(sys.argv[1], "x") as f:
    f.write(secrets.token_urlsafe(36))' "$keyfile"
fi
test -s "$keyfile" || { echo "Empty local benchmark key" >&2; exit 1; }
exec llama-server --host 127.0.0.1 --port "${PORT:-18736}" -m "$MODEL" \
  --alias glyphwire-local --no-webui --parallel 1 --ctx-size 8192 \
  --cache-ram 0 --no-cache-prompt --reasoning off --perf \
  --api-key-file "$keyfile" --cors-origins localhost --no-slots "$@"
