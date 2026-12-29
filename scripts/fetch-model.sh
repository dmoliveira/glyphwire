#!/bin/sh
# Optional, pinned open weights. Only the local benchmark needs a model.
set -eu
case "${1:-instruct}" in
  instruct)
    repo=unsloth/Qwen3-4B-Instruct-2507-GGUF
    rev=a06e946bb6b655725eafa393f4a9745d460374c9
    file=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
    hash=3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597 ;;
  coder)
    repo=Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF
    rev=f86cb2c1fa58255f8052cc32aeede1b7482d4361
    file=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf
    hash=cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046 ;;
  smol)
    repo=HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF
    rev=2d4a76a30b4af41ecd395c35725ac11688d4cfe4
    file=smollm2-1.7b-instruct-q4_k_m.gguf
    hash=decd2598bc2c8ed08c19adc3c8fdd461ee19ed5708679d1c54ef54a5a30d4f33 ;;
  *) echo "usage: $0 [instruct|coder|smol]" >&2; exit 2 ;;
esac
mkdir -p .local/models
cd .local/models
verify() {
  printf '%s  %s\n' "$hash" "$1" | shasum -a 256 -c - >&2
}
if [ ! -f "$file" ]; then
  curl --location --fail --silent --show-error --retry 3 --continue-at - \
    -o "$file.part" "https://huggingface.co/$repo/resolve/$rev/$file"
  verify "$file.part"
  mv "$file.part" "$file"
else
  verify "$file"
fi
printf '%s/%s\n' "$PWD" "$file"
