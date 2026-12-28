#!/bin/sh
set -eu
: "${MODEL:?Set MODEL to an absolute GGUF path}"
exec llama-server --host 127.0.0.1 --port "${PORT:-18736}" -m "$MODEL" \
  --alias glyphwire-local --no-webui --parallel 1 --ctx-size 8192 \
  --cache-ram 0 --no-cache-prompt --reasoning off --perf "$@"
