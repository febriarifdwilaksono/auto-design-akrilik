"""Place processed keychains on sheets and write print / cut / info SVGs (mm units).

All three SVGs share the same corner registration marks, so they line up exactly
when imported into separate CorelDRAW layers.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

from .config import SheetSpec
from .ganci import GanciItem

CUT_COLOR = "#FF0000"   # hairline red = cut, common laser convention
CUT_WIDTH = 0.01
MARK = 5.0              # registration mark size


@dataclass
class Placement:
    item: GanciItem
    x: float
    y: float


def rotated(it: GanciItem) -> GanciItem:
    """Same keychain turned 90 deg clockwise (art file, cut line and hole all rotated)."""
    from dataclasses import replace
    from PIL import Image
    H = it.box_h_mm
    png = it.art_png.with_name(it.art_png.stem + "_r90.png")
    if not png.exists() or png.stat().st_mtime < it.art_png.stat().st_mtime:
        Image.open(it.art_png).rotate(-90, expand=True).save(png, dpi=(300, 300))
    tf = lambda x, y: (H - y, x)
    hx, hy = it.hole_center
    return replace(it, art_png=png, art_w_mm=it.art_h_mm, art_h_mm=it.art_w_mm,
                   art_x_mm=H - (it.art_y_mm + it.art_h_mm), art_y_mm=it.art_x_mm,
                   cut=[[tf(x, y) for x, y in poly] for poly in it.cut], hole_center=tf(hx, hy),
                   box_w_mm=it.box_h_mm, box_h_mm=it.box_w_mm)


def _shelf(items: list[GanciItem], sheet: SheetSpec) -> list[list[Placement]]:
    sheets: list[list[Placement]] = []
    cur: list[Placement] = []
    start = sheet.margin_mm + MARK + 3
    x = y = start
    row_h = 0.0
    max_x = sheet.width_mm - start
    max_y = sheet.height_mm - start
    for it in items:
        if x + it.box_w_mm > max_x:
            x, y, row_h = start, y + row_h + sheet.gap_mm, 0.0
        if y + it.box_h_mm > max_y:
            sheets.append(cur)
            cur, x, y, row_h = [], start, start, 0.0
        cur.append(Placement(it, x, y))
        x += it.box_w_mm + sheet.gap_mm
        row_h = max(row_h, it.box_h_mm)
    if cur:
        sheets.append(cur)
    return sheets


def _used_height(sheets: list[list[Placement]]) -> float:
    last = sheets[-1] if sheets else []
    return max((p.y + p.item.box_h_mm for p in last), default=0.0)


def pack(items: list[GanciItem], sheet: SheetSpec, allow_rotate: bool = True,
         group=lambda it: "") -> list[list[Placement]]:
    """Shelf packing that wastes less acrylic.

    Items of the same group (order) stay together so pieces are easy to sort after cutting.
    Within a group, items are sorted by height so each row is filled evenly. With
    allow_rotate, tall pieces may be laid sideways; the layout that needs fewer sheets
    (then less height on the last sheet) wins.
    """
    def arrange(rot: bool) -> list[list[Placement]]:
        prepared = [rotated(i) if rot and i.box_h_mm > i.box_w_mm * 1.15 else i for i in items]
        order = {}
        for i in prepared:
            order.setdefault(group(i), len(order))
        prepared.sort(key=lambda i: (order[group(i)], -i.box_h_mm))
        return _shelf(prepared, sheet)

    best = arrange(False)
    if allow_rotate and items:
        alt = arrange(True)
        if len(alt) < len(best) or (len(alt) == len(best) and _used_height(alt) < _used_height(best) - 5):
            best = alt
    return best


def utilisation(sheets: list[list[Placement]], sheet: SheetSpec) -> float:
    """Share of the used sheet area covered by piece bounding boxes (last sheet up to used height)."""
    if not sheets:
        return 0.0
    used = (len(sheets) - 1) * sheet.width_mm * sheet.height_mm + sheet.width_mm * (_used_height(sheets) + sheet.margin_mm)
    pieces = sum(p.item.box_w_mm * p.item.box_h_mm for s in sheets for p in s)
    return pieces / used if used else 0.0


def _svg_open(sheet: SheetSpec) -> str:
    w, h = sheet.width_mm, sheet.height_mm
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n')


def _marks(sheet: SheetSpec) -> str:
    m, w, h = sheet.margin_mm, sheet.width_mm, sheet.height_mm
    out = []
    for cx, cy in [(m, m), (w - m - MARK, m), (m, h - m - MARK), (w - m - MARK, h - m - MARK)]:
        out.append(f'<rect x="{cx}" y="{cy}" width="{MARK}" height="{MARK}" fill="#000000"/>')
    return "\n".join(out) + "\n"


def write_sheet(placements: list[Placement], sheet: SheetSpec, out_dir: Path, name: str, order_id: str) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    marks = _marks(sheet)  # always present: needed to align layers in CorelDRAW

    prn = [_svg_open(sheet), marks]
    cut = [_svg_open(sheet), marks]
    info = [_svg_open(sheet), marks]
    for p in placements:
        it = p.item
        data = base64.b64encode(it.art_png.read_bytes()).decode()
        prn.append(f'<image x="{p.x + it.art_x_mm:.3f}" y="{p.y + it.art_y_mm:.3f}" '
                   f'width="{it.art_w_mm:.3f}" height="{it.art_h_mm:.3f}" '
                   f'xlink:href="data:image/png;base64,{data}"/>\n')
        for poly in it.cut:
            pts = " ".join(f"{p.x + x:.3f},{p.y + y:.3f}" for x, y in poly)
            cut.append(f'<polygon points="{pts}" fill="none" stroke="{CUT_COLOR}" stroke-width="{CUT_WIDTH}"/>\n')
        hx, hy = it.hole_center
        cut.append(f'<circle cx="{p.x + hx:.3f}" cy="{p.y + hy:.3f}" r="{it.hole_r:.3f}" '
                   f'fill="none" stroke="{CUT_COLOR}" stroke-width="{CUT_WIDTH}"/>\n')
        label = it.label or f"{order_id}-{it.index:02d}"
        info.append(f'<text x="{p.x:.2f}" y="{p.y + it.box_h_mm + 2.5:.2f}" font-size="2" '
                    f'font-family="Arial" fill="#0000FF">{label}</text>\n')

    paths = {}
    for kind, parts in (("cetak", prn), ("potong", cut), ("info", info)):
        parts.append("</svg>\n")
        f = out_dir / f"{name}_{kind}.svg"
        f.write_text("".join(parts), encoding="utf-8")
        paths[kind] = f
    return paths
