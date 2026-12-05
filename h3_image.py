"""Launch the S4000 native-2K image engine, shared by CLI and ComfyUI."""

import argparse
import os
from pathlib import Path
import re
import signal
import struct
import subprocess
import warnings

if __package__:
    from .prepare_models import DATA, ROOT, SPECS, path_for
else:
    from prepare_models import DATA, ROOT, SPECS, path_for

RUNTIME = Path(os.getenv("H3_IMAGE_RUNTIME", "/opt/h3-image-runtime"))
SIGMAS = "1.0,0.9675236940383911,0.8875485062599182,0.75,0.5327739119529724,0.23200887441635132,0.0"
REMOVED = ("GGML_MUSA_QUANT_F16", "GGML_MUSA_F16_OUT_F32", "GGML_CUDA_CUBLAS_COMPUTE_TYPE")
SIX_STEPS = re.compile(r"\b([1-6])/6\s+-\s+[\d.]+s/it")
SAVED_IMAGE = "1/1 images saved"


def check(require_models=True):
    components = [RUNTIME / name for name in ("sd-cli", "native_flash_bridge.so", "flash_audit.so", "matrix_route.so")]
    for path in components:
        if not path.is_file():
            raise RuntimeError(f"缺少 S4000 引擎组件 · {path}")
    if require_models:
        for role, spec in SPECS.items():
            path = path_for(role)
            if not path.is_file() or path.stat().st_size != spec["bytes"]:
                raise RuntimeError(f"权重尚未就绪 · {path} · 运行 python3 prepare_models.py diffusion")


def matrix_shapes(width, height, reference_size):
    output = width * height // 1024
    sizes = {output}
    if reference_size:
        ref_w, ref_h = reference_size
        sizes.update(output + x * y for x in (ref_w // 32, (ref_w + 31) // 32)
                     for y in (ref_h // 32, (ref_h + 31) // 32))
    return ";".join(f"112,111,{m},{n},5376,5376,5376,28672" for m in (24966, 3706) for n in sorted(sizes)) + ";" + ";".join(
        f"112,111,5376,{n},14336,14336,14336,5376" for n in sorted(sizes))


def invocation(prompt, width, height, seed, output, reference=None, reference_size=None):
    if not prompt.strip():
        raise ValueError("请填写提示词")
    if min(width, height) < 512 or max(width, height) > 2880 or width % 32 or height % 32 or width * height > 4_250_000:
        raise ValueError("宽高须为 32 的倍数，单边 512–2880，总像素不超过 425 万")
    command = [
        str(RUNTIME / "sd-cli"), "--mode", "img_gen",
        "--diffusion-model", str(path_for("diffusion")), "--llm", str(path_for("encoder")),
        "--vae", str(path_for("vae")), "--backend", "gpu,te=cpu", "--max-vram", "42",
        "--auto-fit", "on", "--conv-direct", "off", "--flash-attn", "off", "--vae-tiling",
        "--width", str(width), "--height", str(height), "--steps", "6", "--cfg-scale", "1",
        "--sampling-method", "lcm", "--sigmas", SIGMAS, "--rng", "cpu", "--seed", str(seed),
        "--output", str(output), "--threads", "15", "--extra-sample-args",
        "noise_scale_start=1.10,noise_scale_end=0.90,noise_clip_std=0",
        "--model-args", "minimax_h3_attn_chunk_budget=0",
    ]
    if reference is not None:
        command.extend(["--ref-image", str(reference)])
    command.extend(["--prompt", prompt, "-v"])
    env = {key: value for key, value in os.environ.items() if key not in REMOVED}
    env.update({
        "SD_MUSA_EXIT_RESET": "1", "GGML_CUDA_DISABLE_GRAPHS": "1", "MUSA_CONTINUOUS_COUNT": "1",
        "OMP_NUM_THREADS": "15", "GGML_MUSA_H3_TILELANG_SO": str(RUNTIME / "flash_audit.so"),
        "H3_FUSED_IMPL": str(RUNTIME / "native_flash_bridge.so"),
        "LD_PRELOAD": str(RUNTIME / "matrix_route.so"), "H3_MATRIX_MODE": "tf32",
        "H3_MATRIX_SHAPES": matrix_shapes(width, height, reference_size),
        "H3_MATRIX_LOG": str(output.with_suffix(".matrices.tsv")),
    })
    return command, env


def render(prompt, width, height, seed, output, reference=None, reference_size=None):
    check()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    command, env = invocation(prompt, width, height, seed, output, reference, reference_size)
    log = output.with_suffix(".log")
    with log.open("wb") as stream:
        result = subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                timeout=900, check=False)
    trace = log.read_text(errors="replace")
    _, saved, cleanup = trace.rpartition(SAVED_IMAGE)
    released_then_aborted = (
        result.returncode == -signal.SIGABRT
        and re.search(r"MUSA_EXIT_CLEANUP end status=0\s+corrupted double-linked list\s*$", cleanup) is not None
    )
    if not saved or (result.returncode and not released_then_aborted) or set(SIX_STEPS.findall(trace)) != set("123456"):
        raise RuntimeError(f"S4000 推理或导出失败 · {log} · exit={result.returncode}")
    with output.open("rb") as source:
        header = source.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
            or struct.unpack(">II", header[16:24]) != (width, height)):
        raise RuntimeError(f"输出不是预期的原生 PNG · {output}")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(output),
                    "-f", "null", "-"], check=True, timeout=30)
    if released_then_aborted:
        warnings.warn("S4000 进程在保存图片并释放设备后异常退出，输出 PNG 已通过完整解码校验", stacklevel=2)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "check-runtime", "example", "generate"))
    parser.add_argument("--prompt-file", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--width", type=int, default=1728)
    parser.add_argument("--height", type=int, default=2304)
    parser.add_argument("--seed", type=int, default=2026120582)
    args = parser.parse_args()
    if args.action.startswith("check"):
        check(require_models=args.action == "check")
        print("H3 Image S4000 检查通过")
        return
    if args.action == "example":
        args.prompt_file = ROOT / "examples/text.txt"
        args.output = args.output or DATA / "output" / "quickstart.png"
    if args.prompt_file is None or args.output is None or args.output.suffix.lower() != ".png":
        parser.error("请提供 --prompt-file 和 .png 格式的 --output")
    size = None
    if args.reference:
        dimensions = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                             "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                             args.reference], text=True).strip()
        size = tuple(map(int, dimensions.split(",")))
        args.reference = args.reference.resolve()
    result = render(args.prompt_file.read_text(), args.width, args.height, args.seed,
                    args.output, args.reference, size)
    print(result)


if __name__ == "__main__":
    main()
