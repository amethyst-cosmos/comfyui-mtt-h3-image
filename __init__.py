"""ComfyUI entry point for the standalone S4000 image node."""

from pathlib import Path
import shutil
import tempfile

import numpy as np
from PIL import Image
import torch
from aiohttp import web
from server import PromptServer

from .h3_image import check, render
from .prepare_models import DATA


class H3S4000Image:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "width": ("INT", {"default": 1728, "min": 512, "max": 2880, "step": 32}),
                "height": ("INT", {"default": 2304, "min": 512, "max": 2880, "step": 32}),
                "seed": ("INT", {"default": 2026120582, "min": 0, "max": 4294967295}),
            },
            "optional": {"reference": ("IMAGE",)},
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "generate"
    CATEGORY = "H3 Image"

    def generate(self, prompt, width, height, seed, reference=None):
        with tempfile.TemporaryDirectory(prefix="h3-image-") as directory:
            root = Path(directory)
            source = None
            size = None
            if reference is not None:
                if reference.shape[0] != 1:
                    raise ValueError("参考图入口每次接收一张图片")
                source = root / "reference.png"
                pixels = reference[0].detach().cpu().numpy()
                image = Image.fromarray((pixels.clip(0, 1) * 255).round().astype(np.uint8)).convert("RGB")
                size = image.size
                image.save(source)
            try:
                output = render(prompt, width, height, seed, root / "image.png", source, size)
            except Exception as error:
                log = root / "image.log"
                if log.is_file():
                    logs = DATA / "logs"
                    logs.mkdir(parents=True, exist_ok=True)
                    saved = logs / f"{root.name}.log"
                    shutil.copyfile(log, saved)
                    raise RuntimeError(f"{error}\n推理日志 · {saved}") from error
                raise
            with Image.open(output) as image:
                pixels = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
            return (torch.from_numpy(pixels).unsqueeze(0),)


NODE_CLASS_MAPPINGS = {"H3S4000Image": H3S4000Image}
NODE_DISPLAY_NAME_MAPPINGS = {"H3S4000Image": "H3 Image · S4000 原生 2K"}
WEB_DIRECTORY = "./web"


@PromptServer.instance.routes.get("/h3-image/readiness")
async def readiness(_request):
    try:
        check(require_models=False)
    except RuntimeError:
        return web.json_response({"status": "runtime-unavailable"})
    try:
        check()
    except RuntimeError:
        return web.json_response({"status": "models-unavailable"})
    return web.json_response({"status": "ready"})
