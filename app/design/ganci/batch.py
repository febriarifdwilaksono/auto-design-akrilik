"""Gabung Lembar Produksi: combine all ready orders onto full acrylic sheets.

Every order normally gets its own 900x600 mm sheet, which wastes acrylic when an order has
only a few keychains. This tool takes every processed order in DESIGN/GANCI/HASIL whose items are
all approved and not yet combined, packs all keychains together (pieces of one order stay
next to each other, labelled ORDER-NN in the INFO layer), and writes combined sheets to
DESIGN/GANCI/HASIL/_LEMBAR_GABUNGAN/<date_time>/.

Orders with items flagged for a check are included; the flags are listed in the report.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from app.paths import GANCI_HASIL

from .agent import item_from_dict
from .config import SheetSpec
from .layout import pack, utilisation, write_sheet

MARKER = ".sudah_digabung"


def collect(done_root: Path, include_combined: bool = False):
    ready, waiting = [], []
    for out in sorted(done_root.glob("*/_output")):
        f = out / "items.json"
        if not f.exists():
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        if data.get("pending"):  # items needing a look are already included; only report them
            waiting.append((data["order"], data["pending"]))
        if (out / MARKER).exists() and not include_combined:
            continue
        items = [item_from_dict(d, out) for d in data["items"]]
        items = [i for i in items if i.art_png.exists()]
        if items:
            ready.append((data["order"], out, items))
    return ready, waiting


def combine(done_root: Path, sheet: SheetSpec | None = None, use_corel: bool = True,
            include_combined: bool = False) -> Path | None:
    sheet = sheet or SheetSpec()
    ready, waiting = collect(done_root, include_combined)
    lines = [f"Gabung Lembar Produksi - {datetime.now():%d-%m-%Y %H:%M}", ""]
    if waiting:
        lines.append("Ikut digabung, tapi ada item PERLU CEK (ditandai CEK):")
        lines += [f"  - {o}: {n} item" for o, n in waiting]
        lines.append("")
    if not ready:
        lines.append("Tidak ada order siap yang belum digabung.")
        print("\n".join(lines))
        return None

    items = [it for _, _, its in ready for it in its]
    sep_sheets = sum(len(pack(its, sheet, allow_rotate=False)) for _, _, its in ready)
    sheets = pack(items, sheet, allow_rotate=True, group=lambda it: it.label.rsplit("-", 1)[0])
    target = done_root / "_LEMBAR_GABUNGAN" / f"{datetime.now():%Y%m%d_%H%M%S}"
    target.mkdir(parents=True, exist_ok=True)

    from .run import proof_png
    for n, placements in enumerate(sheets, 1):
        name = f"GABUNGAN_lembar{n}"
        svgs = write_sheet(placements, sheet, target, name, "GABUNGAN")
        proof_png(placements, sheet, target / f"{name}_proof.png")
        orders_here = sorted({p.item.label.rsplit("-", 1)[0] for p in placements})
        lines.append(f"Lembar {n}: {len(placements)} ganci dari {len(orders_here)} order -> {name}.cdr")
        lines.append("    order: " + ", ".join(orders_here))
        if use_corel:
            try:
                from .corel import build_cdr
                build_cdr(svgs, sheet.width_mm, sheet.height_mm, sheet.margin_mm, target / f"{name}.cdr")
            except Exception as e:
                lines.append(f"    CorelDRAW GAGAL: {e} (SVG tetap tersedia)")

    lines += ["", f"Total: {len(items)} ganci dari {len(ready)} order.",
              f"Lembar akrilik: {len(sheets)} (kalau per order terpisah: {sep_sheets}).",
              f"Pemakaian area lembar: {utilisation(sheets, sheet):.0%}.", "",
              "Rincian per order:"]
    for order, out, its in ready:
        lines.append(f"  - {order}: {len(its)} ganci")
        (out / MARKER).write_text(target.name, encoding="utf-8")
    (target / "daftar_gabungan.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return target


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--done", type=Path, default=GANCI_HASIL)
    ap.add_argument("--ulang", action="store_true", help="ikutkan juga order yang sudah pernah digabung")
    ap.add_argument("--no-corel", action="store_true")
    a = ap.parse_args()
    t = combine(a.done, use_corel=not a.no_corel, include_combined=a.ulang)
    if t:
        import os
        os.startfile(t)  # open the folder for the operator


if __name__ == "__main__":
    main()
