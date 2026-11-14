"""Side-by-side review images (original | cut-out with cut line) for manual checking.

No API calls: quality is judged locally (app.design.ganci.qa) and by the designer.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def composite(original: Path, art_png: Path, cut: list[list[tuple[float, float]]],
              art_xy_mm: tuple[float, float], box_mm: tuple[float, float], side_px: int = 512) -> bytes:
    """Side-by-side PNG: original | cut-out on checkerboard with cut line."""
    orig = cv2.imread(str(original), cv2.IMREAD_COLOR)
    oh, ow = orig.shape[:2]
    f = side_px / max(oh, ow)
    left = cv2.resize(orig, (max(1, int(ow * f)), max(1, int(oh * f))))

    bw, bh = box_mm
    s = side_px / max(bw, bh)  # px per mm
    W, H = int(bw * s) + 2, int(bh * s) + 2
    yy, xx = np.mgrid[0:H, 0:W]
    right = np.where(((yy // 12 + xx // 12) % 2)[..., None] == 0, 200, 160).astype(np.uint8).repeat(3, 2)
    art = cv2.imread(str(art_png), cv2.IMREAD_UNCHANGED)
    ax, ay = art_xy_mm
    aw = max(1, int(art.shape[1] * s * 25.4 / 300))
    ah = max(1, int(art.shape[0] * s * 25.4 / 300))
    art = cv2.resize(art, (aw, ah), interpolation=cv2.INTER_AREA)
    x0, y0 = int(ax * s), int(ay * s)
    roi = right[y0:y0 + ah, x0:x0 + aw]
    art = art[:roi.shape[0], :roi.shape[1]]
    a = art[..., 3:4] / 255.0
    roi[:] = (art[..., :3] * a + roi * (1 - a)).astype(np.uint8)
    for poly in cut:
        pts = np.array([[x * s, y * s] for x, y in poly], np.int32)
        cv2.polylines(right, [pts], True, (0, 0, 255), 2, cv2.LINE_AA)

    h = max(left.shape[0], right.shape[0])
    pad = lambda im: cv2.copyMakeBorder(im, 0, h - im.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    combo = np.hstack([pad(left), np.full((h, 16, 3), 255, np.uint8), pad(right)])
    return cv2.imencode(".png", combo)[1].tobytes()


def save_composite(png: bytes, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return path
