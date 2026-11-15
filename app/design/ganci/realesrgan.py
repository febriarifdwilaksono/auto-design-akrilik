"""Real-ESRGAN restoration (blur, JPEG artefacts, low resolution) running locally with PyTorch.

Architecture: RRDBNet (ESRGAN), as published by xinntao/Real-ESRGAN. Weights are the official
release files in models/:
  - RealESRGAN_x4plus_anime_6B.pth  (illustration / anime, 6 RRDB blocks)
  - RealESRGAN_x4plus.pth           (photos, 23 RRDB blocks)
Runs tiled on the GPU through ONNX Runtime DirectML (any DirectX 12 GPU, incl. AMD Radeon iGPU);
the .onnx files are exported once from the .pth. Falls back to PyTorch on the CPU.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

MODELS = Path(__file__).resolve().parents[3] / "models"


def _build(num_block: int):
    import torch
    from torch import nn
    import torch.nn.functional as F

    class RDB(nn.Module):
        def __init__(self, nf=64, gc=32):
            super().__init__()
            self.conv1 = nn.Conv2d(nf, gc, 3, 1, 1)
            self.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1)
            self.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1)
            self.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1)
            self.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1)
            self.lrelu = nn.LeakyReLU(0.2, True)

        def forward(self, x):
            x1 = self.lrelu(self.conv1(x))
            x2 = self.lrelu(self.conv2(torch.cat((x, x1), 1)))
            x3 = self.lrelu(self.conv3(torch.cat((x, x1, x2), 1)))
            x4 = self.lrelu(self.conv4(torch.cat((x, x1, x2, x3), 1)))
            x5 = self.conv5(torch.cat((x, x1, x2, x3, x4), 1))
            return x5 * 0.2 + x

    class RRDB(nn.Module):
        def __init__(self, nf=64, gc=32):
            super().__init__()
            self.rdb1, self.rdb2, self.rdb3 = RDB(nf, gc), RDB(nf, gc), RDB(nf, gc)

        def forward(self, x):
            return self.rdb3(self.rdb2(self.rdb1(x))) * 0.2 + x

    class RRDBNet(nn.Module):
        def __init__(self, nb, nf=64, gc=32):
            super().__init__()
            self.conv_first = nn.Conv2d(3, nf, 3, 1, 1)
            self.body = nn.Sequential(*[RRDB(nf, gc) for _ in range(nb)])
            self.conv_body = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1)
            self.conv_last = nn.Conv2d(nf, 3, 3, 1, 1)
            self.lrelu = nn.LeakyReLU(0.2, True)

        def forward(self, x):
            feat = self.conv_first(x)
            feat = feat + self.conv_body(self.body(feat))
            feat = self.lrelu(self.conv_up1(F.interpolate(feat, scale_factor=2, mode="nearest")))
            feat = self.lrelu(self.conv_up2(F.interpolate(feat, scale_factor=2, mode="nearest")))
            return self.conv_last(self.lrelu(self.conv_hr(feat)))

    return RRDBNet(num_block)


@lru_cache(maxsize=2)
def _model(kind: str):
    import torch
    name, nb = ("RealESRGAN_x4plus_anime_6B.pth", 6) if kind == "anime" else ("RealESRGAN_x4plus.pth", 23)
    net = _build(nb)
    state = torch.load(MODELS / name, map_location="cpu", weights_only=True)
    net.load_state_dict(state.get("params_ema", state.get("params", state)), strict=True)
    net.eval()
    torch.set_num_threads(max(1, __import__("os").cpu_count() or 1))
    return net


def _onnx_name(kind: str) -> str:
    return "RealESRGAN_x4plus_anime_6B.onnx" if kind == "anime" else "RealESRGAN_x4plus.onnx"


def export_onnx(kind: str) -> Path:
    """One-time conversion .pth -> .onnx (needs torch + onnx) so the GPU can run it via DirectML."""
    import torch
    out = MODELS / _onnx_name(kind)
    tmp = out.with_suffix(".tmp")
    torch.onnx.export(_model(kind), torch.rand(1, 3, 64, 64), str(tmp), input_names=["in"], output_names=["out"],
                      dynamic_axes={"in": {2: "h", 3: "w"}, "out": {2: "H", 3: "W"}}, opset_version=17, dynamo=False)
    tmp.replace(out)
    return out


@lru_cache(maxsize=2)
def _gpu_session(kind: str):
    """ONNX Runtime session on the GPU (DirectML: AMD/Intel/NVIDIA), or None."""
    try:
        import onnxruntime as ort
        if "DmlExecutionProvider" not in ort.get_available_providers():
            return None
        path = MODELS / _onnx_name(kind)
        if not path.exists():
            path = export_onnx(kind)
        return ort.InferenceSession(str(path), providers=["DmlExecutionProvider"])
    except Exception:
        return None


def device(kind: str = "photo") -> str:
    return "GPU" if _gpu_session(kind) is not None else "CPU"


def available(kind: str = "anime") -> bool:
    if (MODELS / _onnx_name(kind)).exists() and _gpu_session(kind) is not None:
        return True
    try:
        import torch  # noqa: F401
    except Exception:
        return False
    name = "RealESRGAN_x4plus_anime_6B.pth" if kind == "anime" else "RealESRGAN_x4plus.pth"
    return (MODELS / name).exists()


def upscale4(bgr: np.ndarray, kind: str = "anime", tile: int = 256, pad: int = 12) -> np.ndarray:
    """4x restoration of a BGR uint8 image, processed in overlapping tiles (GPU first, CPU fallback)."""
    sess = _gpu_session(kind)
    if sess is not None:
        try:
            return _tiled(bgr, lambda a: np.clip(sess.run(None, {"in": a[None]})[0][0], 0, 1), tile, pad)
        except Exception:
            _gpu_session.cache_clear()  # GPU out of memory / reset -> finish this image on the CPU
    import torch
    net = _model(kind)
    torch.set_num_threads(max(1, __import__("os").cpu_count() or 1))
    with torch.inference_mode():
        return _tiled(bgr, lambda a: net(torch.from_numpy(a)[None])[0].clamp_(0, 1).numpy(), tile, pad)


def _tiled(bgr: np.ndarray, run, tile: int, pad: int) -> np.ndarray:
    """run(CHW float32 0-1) -> CHW 4x. Overlapping tiles keep memory bounded and hide seams."""
    img = bgr[..., ::-1].astype(np.float32) / 255.0
    h, w = img.shape[:2]
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - pad), max(0, x - pad)
            y1, x1 = min(h, y + tile + pad), min(w, x + tile + pad)
            r = run(np.ascontiguousarray(img[y0:y1, x0:x1].transpose(2, 0, 1))).transpose(1, 2, 0)
            ty, tx = (y - y0) * 4, (x - x0) * 4
            th, tw = (min(h, y + tile) - y) * 4, (min(w, x + tile) - x) * 4
            out[y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[ty:ty + th, tx:tx + tw]
    return (out[..., ::-1] * 255.0 + 0.5).astype(np.uint8)
