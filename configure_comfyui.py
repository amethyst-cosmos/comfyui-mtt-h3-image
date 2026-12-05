"""Install the H3 text example as the default graph in the pinned frontend."""

import argparse
import hashlib
import json
from pathlib import Path


DEFAULT_ASSET = "assets/workflowStore-DSRKd9qO.js"
STOCK_SHA256 = "c1124536a6912724010b0c24680794cabc169a4c24ed9f5e0754042a390deafe"
START = "q={last_node_id:"
END = ",fe=JSON.stringify(q),J="


def install(frontend):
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frontend_static", type=Path)
    install(parser.parse_args().frontend_static)
