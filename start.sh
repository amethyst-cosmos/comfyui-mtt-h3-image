#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
base="${H3_IMAGE_COMFY_BASE:-/root/h3-s4000-app}"
data="${H3_IMAGE_DATA:-/root/autodl-tmp/h3-image}"
comfy="${COMFYUI_DIR:-$base/ComfyUI}"
python="${COMFYUI_PYTHON:-$base/venv/bin/python}"
plugin="$comfy/custom_nodes/comfyui-mtt-h3-image"
torch_lib="$(dirname "$python")/../lib/python3.12/site-packages/torch/lib"

mkdir -p "$data"/{input,output,user/default/workflows}
if [[ ! -f "$data/.examples-installed" ]]; then
    cp -n "$repo/examples/demo-reference.jpg" "$data/input/h3-demo-reference.jpg"
    cp -n "$repo"/examples/*.workflow.json "$data/user/default/workflows/"
    touch "$data/.examples-installed"
fi
mkdir -p "$comfy/custom_nodes"
if [[ ! -e "$plugin" && ! -L "$plugin" ]]; then
    ln -s "$repo" "$plugin"
fi
if [[ "$(realpath "$plugin")" != "$repo" ]]; then
    printf 'ComfyUI 节点目录指向了另一份安装 · %s\n' "$plugin" >&2
    exit 1
fi
if [[ -d "$torch_lib" ]]; then
    export LD_LIBRARY_PATH="$torch_lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
export H3_IMAGE_DATA="$data"
cd "$comfy"
exec "$python" main.py --cpu --listen "${COMFYUI_LISTEN:-127.0.0.1}" --port "${COMFYUI_PORT:-6006}" \
    --input-directory "$data/input" --output-directory "$data/output" --user-directory "$data/user" \
    --disable-all-custom-nodes --whitelist-custom-nodes comfyui-mtt-h3-image
