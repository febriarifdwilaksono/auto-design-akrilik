"""Keychain artwork processing: enhance -> remove background -> fit to max area -> contour cut line.

Output per item: a transparent print PNG and a cut path (mm, item-local, origin top-left).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .config import GanciSpec

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


@dataclass
class GanciItem:
    index: int
    source: Path
    art_png: Path
    art_w_mm: float
    art_h_mm: float
    art_x_mm: float
    art_y_mm: float
    cut: list[list[tuple[float, float]]]
    hole_center: tuple[float, float]
    hole_r: float
    box_w_mm: float
    box_h_mm: float
    warnings: list[str] = field(default_factory=list)
    label: str = ""          # e.g. "SHP-123-04"; used when several orders share one sheet


def _shape_from_mask(mask: np.ndarray, scale: float):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polys = [Polygon((p[0][0] * scale, p[0][1] * scale) for p in c) for c in contours if len(c) >= 3]
    return unary_union([p.buffer(0) for p in polys if p.area > 0])


def _outline(mask: np.ndarray, scale: float, spec: GanciSpec):
    """Cut outline (offset + ring tab) for a given mm-per-pixel scale."""
    shape = _shape_from_mask(mask, scale)
    outline = shape.buffer(spec.cut_offset_mm, join_style=1)
    minx, miny, maxx, maxy = outline.bounds
    r_tab = spec.hole_diameter_mm / 2 + spec.hole_tab_mm
    # Tab on the top edge, at the column where the artwork is highest near the centre.
    cx = (minx + maxx) / 2
    top_y = miny
    tab = Point(cx, top_y - spec.hole_diameter_mm / 2 + 0.6).buffer(r_tab)
    hole = (cx, top_y - spec.hole_diameter_mm / 2 + 0.6)
    merged = unary_union([outline, tab]).buffer(1.0).buffer(-1.0)
    return merged.simplify(0.05), hole


def process_image(index: int, src: Path, out_dir: Path, spec: GanciSpec, strategy: str = "auto",
                  crop: list[float] | None = None) -> GanciItem:
    from .enhance import enhance

    warnings: list[str] = []
    # Target long side in px for print_dpi at the largest allowed side.
    target_px = int(math.sqrt(spec.max_area_mm2) * 1.6 / 25.4 * spec.print_dpi)
    rgba = enhance(src, target_px, warnings, remove_bg=spec.remove_background, upscale=spec.upscale, strategy=strategy, crop=crop)

    alpha = rgba[..., 3]
    fg = (alpha > 40).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # Drop tiny specks left by background removal.
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        keep = np.zeros_like(fg)
        biggest = stats[1:, cv2.CC_STAT_AREA].max()
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] >= 0.02 * biggest:
                keep[lbl == i] = 255
        fg = keep
    ys, xs = np.nonzero(fg)
    if len(xs) == 0:
        raise ValueError("objek tidak terdeteksi setelah hapus background")
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = rgba[y0:y1, x0:x1].copy()
    crop[..., 3] = np.minimum(crop[..., 3], fg[y0:y1, x0:x1])
    mask = fg[y0:y1, x0:x1]
    ph, pw = mask.shape

    # Find scale so the finished outline bbox area == max_area (offset/tab make it non-linear).
    scale = math.sqrt(spec.max_area_mm2 / (pw * ph))
    for _ in range(6):
        outline, _hole = _outline(mask, scale, spec)
        bx0, by0, bx1, by1 = outline.bounds
        area = (bx1 - bx0) * (by1 - by0)
        side = max(bx1 - bx0, by1 - by0)
        f = min(math.sqrt(spec.max_area_mm2 / area), spec.max_side_mm / side)
        if abs(f - 1) < 0.003:
            break
        scale *= f * 0.995
    outline, (hx, hy) = _outline(mask, scale, spec)
    if outline.geom_type != "Polygon":
        outline = max(outline.geoms, key=lambda g: g.area)
        warnings.append("gambar terpisah-pisah: hanya bagian terbesar yang diberi garis potong")
    if outline.interiors:
        outline = Polygon(outline.exterior)

    dpi = 25.4 / scale
    if dpi < spec.min_dpi:
        warnings.append(f"resolusi akhir ~{dpi:.0f} dpi, di bawah {spec.min_dpi}")

    bx0, by0, bx1, by1 = outline.bounds
    dx, dy = -bx0, -by0
    art_w, art_h = pw * scale, ph * scale
    out_dir.mkdir(parents=True, exist_ok=True)
    art_png = out_dir / f"{index:02d}_{src.stem}_{strategy}.png"
    px_w = max(1, round(art_w / 25.4 * spec.print_dpi))
    px_h = max(1, round(art_h / 25.4 * spec.print_dpi))
    Image.fromarray(crop).resize((px_w, px_h), Image.LANCZOS).save(art_png, dpi=(spec.print_dpi,) * 2)

    return GanciItem(
        index, src, art_png, art_w, art_h, dx, dy,
        [[(x + dx, y + dy) for x, y in outline.exterior.coords]],
        (hx + dx, hy + dy), spec.hole_diameter_mm / 2, bx1 - bx0, by1 - by0, warnings,
    )


def list_images(folder: Path) -> list[Path]:
    """Images in the order folder plus one level of sub-folders (e.g. '5x5\', '3x8\')."""
    out = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT]
    for sub in folder.iterdir():
        if sub.is_dir() and not sub.name.startswith("_"):
            out += [p for p in sub.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT]
    return sorted(out, key=lambda p: (str(p.parent.relative_to(folder)), p.name.lower()))
