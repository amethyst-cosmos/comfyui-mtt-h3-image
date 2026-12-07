#!/usr/bin/env bash
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
jupyter_python="${AUTODL_JUPYTER_PYTHON:-python3}"
site="$("$jupyter_python" -c 'import jupyter_server, jupyter_server_proxy, sysconfig; print(sysconfig.get_path("purelib"))')"

install -m 0644 "$repo/autodl_jupyter.py" "$site/h3_image_autodl.py"
metadata="$site/h3_image_autodl-2.0.dist-info"
install -d "$metadata"
cat > "$metadata/METADATA" <<'METADATA'
Metadata-Version: 2.1
Name: h3-image-autodl
Version: 2.0
METADATA
cat > "$metadata/entry_points.txt" <<'ENTRY_POINTS'
[jupyter_serverproxy_servers]
h3-image = h3_image_autodl:comfyui_proxy
ENTRY_POINTS
install -d /etc/jupyter/jupyter_server_config.d
cat > /etc/jupyter/jupyter_server_config.d/h3-image-autostart.json <<'JSON'
{
  "ServerApp": {
    "jpserver_extensions": {"h3_image_autodl": true, "jupyter_server_proxy": true}
  }
}
JSON
