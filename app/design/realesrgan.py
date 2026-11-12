"""Real-ESRGAN restoration (blur, JPEG artefacts, low resolution) running locally with PyTorch.

Architecture: RRDBNet (ESRGAN), as published by xinntao/Real-ESRGAN. Weights are the official
release files in models/:
  - RealESRGAN_x4plus_anime_6B.pth  (illustration / anime, 6 RRDB blocks)
  - RealESRGAN_x4plus.pth           (photos, 23 RRDB blocks)
Runs tiled on CPU so memory stays bounded.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

MODELS = Path(__file__).resolve().parents[2] / "models"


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


def available(kind: str = "anime") -> bool:
    try:
        import torch  # noqa: F401
    except Exception:
        return False
    name = "RealESRGAN_x4plus_anime_6B.pth" if kind == "anime" else "RealESRGAN_x4plus.pth"
    return (MODELS / name).exists()


def upscale4(bgr: np.ndarray, kind: str = "anime", tile: int = 256, pad: int = 12) -> np.ndarray:
    """4x restoration of a BGR uint8 image, processed in overlapping tiles."""
    import torch
    net = _model(kind)
    img = bgr[..., ::-1].astype(np.float32) / 255.0
    h, w = img.shape[:2]
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    with torch.inference_mode():
        for y in range(0, h, tile):
            for x in range(0, w, tile):
                y0, x0 = max(0, y - pad), max(0, x - pad)
                y1, x1 = min(h, y + tile + pad), min(w, x + tile + pad)
                t = torch.from_numpy(np.ascontiguousarray(img[y0:y1, x0:x1].transpose(2, 0, 1)))[None]
                r = net(t)[0].clamp_(0, 1).numpy().transpose(1, 2, 0)
                ty, tx = (y - y0) * 4, (x - x0) * 4
                th, tw = (min(h, y + tile) - y) * 4, (min(w, x + tile) - x) * 4
                out[y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[ty:ty + th, tx:tx + tw]
    return (out[..., ::-1] * 255.0 + 0.5).astype(np.uint8)
