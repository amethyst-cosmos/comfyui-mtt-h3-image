"""Install the H3 text example as the default graph in the pinned frontend."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


DEFAULT_ASSET = "assets/workflowStore-DSRKd9qO.js"
STOCK_SHA256 = "c1124536a6912724010b0c24680794cabc169a4c24ed9f5e0754042a390deafe"
START = "q={last_node_id:"
END = ",fe=JSON.stringify(q),J="
LOADING_NOTICE = (
    '<div id="h3-image-loading" role="status" style="position:fixed;top:45%;left:50%;'
    'transform:translateX(-50%);z-index:100;padding:14px 20px;border-radius:8px;'
    'background:#303742;color:#fff;font:16px system-ui;pointer-events:none">'
    'H3 Image · 正在加载 ComfyUI</div>'
)


def install_default_workflow(frontend):
    workflow = Path(__file__).resolve().parent / "examples/text.workflow.json"
    graph = json.dumps(json.loads(workflow.read_text()), ensure_ascii=True, separators=(",", ":"))
    asset = frontend / DEFAULT_ASSET
    raw = asset.read_bytes()
    contents = raw.decode("utf-8")
    replacement = "q=" + graph
    if replacement + END in contents:
        return
    if hashlib.sha256(raw).hexdigest() != STOCK_SHA256:
        raise ValueError(f"ComfyUI frontend asset differs from the pinned release: {asset}")
    begin = contents.index(START)
    end = contents.index(END, begin)
    updated = asset.with_suffix(".js.new")
    updated.write_text(contents[:begin] + replacement + contents[end:], encoding="utf-8")
    updated.chmod(asset.stat().st_mode & 0o777)
    updated.replace(asset)


def install(frontend):
    install_default_workflow(frontend)
    index = frontend / "index.html"
    html = index.read_text()
    if LOADING_NOTICE not in html:
        index.write_text(html.replace("</body>", f"{LOADING_NOTICE}\n</body>", 1))


def initialize_settings(user_directory):
    settings_path = user_directory / "default" / "comfy.settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
    if "Comfy.TutorialCompleted" in settings:
        return
    settings["Comfy.TutorialCompleted"] = True
    with NamedTemporaryFile(mode="w", dir=settings_path.parent, delete=False) as output:
        json.dump(settings, output, ensure_ascii=False)
        temporary = Path(output.name)
    temporary.replace(settings_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frontend_static", nargs="?", type=Path)
    parser.add_argument("--user-directory", type=Path)
    args = parser.parse_args()
    if args.frontend_static is not None:
        install(args.frontend_static)
    if args.user_directory is not None:
        initialize_settings(args.user_directory)
