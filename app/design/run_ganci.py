"""Process one keychain order folder end-to-end.

Usage:
    .venv\\Scripts\\python.exe -m app.design.run_ganci ORDER_FOLDER [--order-id ID] [--no-corel] [--show-corel]

Input : a folder of raw images (one file = one keychain design).
Output: ORDER_FOLDER/_output/  -> per-item PNGs, sheet SVGs (cetak/potong/info),
        a proof PNG and a .cdr file per sheet, plus report.txt with warnings.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

from .config import GanciSpec, SheetSpec
from .ganci import list_images, process_image
from .layout import pack, write_sheet


def proof_png(placements, sheet: SheetSpec, out: Path, px_per_mm: int = 6):
    """Preview: artwork + red cut lines, for designer/buyer review."""
    w, h = int(sheet.width_mm * px_per_mm), int(sheet.height_mm * px_per_mm)
    canvas = np.full((h, w, 3), 255, np.uint8)
    for p in placements:
        it = p.item
        art = cv2.imread(str(it.art_png), cv2.IMREAD_UNCHANGED)
        aw, ah = max(1, int(it.art_w_mm * px_per_mm)), max(1, int(it.art_h_mm * px_per_mm))
        art = cv2.resize(art, (aw, ah), interpolation=cv2.INTER_AREA)
        x0, y0 = int((p.x + it.art_x_mm) * px_per_mm), int((p.y + it.art_y_mm) * px_per_mm)
        roi = canvas[y0:y0 + ah, x0:x0 + aw]
        art = art[:roi.shape[0], :roi.shape[1]]
        if art.shape[2] == 4:
            a = art[..., 3:4] / 255.0
            roi[:] = (art[..., :3] * a + roi * (1 - a)).astype(np.uint8)
        else:
            roi[:] = art[..., :3]
        for poly in it.cut:
            pts = np.array([[(p.x + x) * px_per_mm, (p.y + y) * px_per_mm] for x, y in poly], np.int32)
            cv2.polylines(canvas, [pts], True, (0, 0, 255), 1, cv2.LINE_AA)
        hx, hy = it.hole_center
        cv2.circle(canvas, (int((p.x + hx) * px_per_mm), int((p.y + hy) * px_per_mm)),
                   int(it.hole_r * px_per_mm), (0, 0, 255), 1, cv2.LINE_AA)
        cv2.putText(canvas, f"{it.index:02d}", (int(p.x * px_per_mm), int((p.y + it.box_h_mm + 3) * px_per_mm)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(str(out), canvas)


def run(folder: Path, order_id: str, use_corel: bool = True, show_corel: bool = False,
        spec: GanciSpec | None = None, sheet: SheetSpec | None = None) -> Path:
    spec, sheet = spec or GanciSpec(), sheet or SheetSpec()
    out = folder / "_output"
    images = list_images(folder)
    if not images:
        raise SystemExit(f"Tidak ada gambar di {folder}")

    items, report = [], [f"Order {order_id}: {len(images)} gambar, luas maks {spec.max_area_mm2/100:.0f} cm2, offset potong {spec.cut_offset_mm} mm, lubang {spec.hole_diameter_mm} mm, lembar {sheet.width_mm:.0f}x{sheet.height_mm:.0f} mm"]
    for i, img in enumerate(images, 1):
        try:
            it = process_image(i, img, out / "items", spec)
            items.append(it)
            status = "PERLU CEK: " + "; ".join(it.warnings) if it.warnings else "OK"
            report.append(f"{i:02d} {img.name}: {it.box_w_mm/10:.1f}x{it.box_h_mm/10:.1f} cm ({it.box_w_mm*it.box_h_mm/100:.1f} cm2) -> {status}")
        except Exception as e:
            report.append(f"{i:02d} {img.name}: GAGAL ({e})")

    for n, placements in enumerate(pack(items, sheet), 1):
        name = f"{order_id}_lembar{n}"
        svgs = write_sheet(placements, sheet, out, name, order_id)
        proof_png(placements, sheet, out / f"{name}_proof.png")
        report.append(f"Lembar {n}: {len(placements)} ganci -> {name}_cetak.svg / _potong.svg / _proof.png")
        if use_corel:
            try:
                from .corel import build_cdr
                cdr = build_cdr(svgs, sheet.width_mm, sheet.height_mm, sheet.margin_mm, out / f"{name}.cdr", visible=show_corel)
                report.append(f"   CorelDRAW: {cdr.name}")
            except Exception as e:
                report.append(f"   CorelDRAW GAGAL: {e} (SVG tetap bisa diimpor manual)")

    (out / "report.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--order-id", default=None)
    ap.add_argument("--no-corel", action="store_true")
    ap.add_argument("--show-corel", action="store_true")
    a = ap.parse_args()
    run(a.folder, a.order_id or a.folder.name, use_corel=not a.no_corel, show_corel=a.show_corel)


if __name__ == "__main__":
    main()
