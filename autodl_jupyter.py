"""Start the image workbench when AutoDL starts its Jupyter Server."""

from pathlib import Path
import subprocess

from jupyter_server.utils import url_path_join
from jupyter_server_proxy.handlers import LocalProxyHandler
from tornado.web import HTTPError


class ComfyUIProxy(LocalProxyHandler):
    def initialize(self):
        self.proxy_base = "h3-comfyui/6006"

    def check_origin(self, origin=None):
        return self.request.headers.get("Sec-Fetch-Site") == "same-origin"

    async def prepare(self, *args, **kwargs):
        await super().prepare(*args, **kwargs)
        headers = self.request.headers
        if headers.get("Sec-Fetch-Site") == "cross-site" or (
            "Origin" in headers and not self.check_origin()
        ):
            raise HTTPError(403)

    def get_request_headers_override(self):
        # AutoDL's ingress has already replaced the browser-facing Host.
        # Normalize only this authenticated, same-origin hop to the local service.
        headers = {"Host": "localhost:6006"}
        if "Origin" in self.request.headers:
            headers["Origin"] = "http://localhost:6006"
        return headers

    def get_client_uri(self, protocol, host, port, proxied_path):
        # ComfyUI takes a URL-encoded workflow filename as a single path parameter.
        prefix = url_path_join(self.base_url, self.proxy_base)
        raw_path = self.request.path.removeprefix(prefix) or "/"
        query = f"?{self.request.query}" if self.request.query else ""
        return f"{protocol}://{host}:{port}{raw_path}{query}"


def _jupyter_server_extension_points():
    return [{"module": "h3_image_autodl"}]


def comfyui_proxy():
    return {
        "port": 6006,
        "launcher_entry": {
            "title": "H3 Image · ComfyUI",
            "path_info": "h3-comfyui/6006/",
        },
    }


def _load_jupyter_server_extension(serverapp):
    web_app = serverapp.web_app
    prefix = url_path_join(web_app.settings["base_url"], "h3-comfyui")
    web_app.add_handlers(".*", [(f"{prefix}/(6006)(/.*|)", ComfyUIProxy)])
    repo = Path("/root/comfyui-mtt-h3-image")
    log_path = Path("/var/log/h3-image-comfyui.log")
    with log_path.open("ab") as log:
        subprocess.Popen(
            ["flock", "-n", "/run/lock/h3-image-comfyui.lock", "bash", str(repo / "start.sh")],
            cwd=repo,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    serverapp.log.info("H3 Image ComfyUI startup requested. Log: %s", log_path)
