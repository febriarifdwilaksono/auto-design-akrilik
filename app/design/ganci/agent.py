"""Design order agent (A6 Design & Prepress) for acrylic keychains. 100% local, no API cost.

For every customer image:
  1. HD upscale + detail (once).
  2. Run several background-removal methods (colour key, BiRefNet, ISNet general/anime,
     BiRefNet portrait for photos). AI runs locally (ISNet on GPU via DirectML, BiRefNet on CPU).
  3. Local QA picks the consensus cut-out. Strong agreement + sanity checks -> auto OK;
     otherwise the item is marked PERLU CEK and the designer picks an alternative in the
     manual check page (menu "4. Cek Manual Order").
Then: pack -> SVG (cetak/potong/info) -> CorelDRAW .cdr -> report + review images.

Usage:
  .venv\\Scripts\\python.exe -m app.design.ganci.agent ORDER_FOLDER [--order-id ID]
  .venv\\Scripts\\python.exe -m app.design.ganci.agent --watch DESIGN\\GANCI\\ORDER --done DESIGN\\GANCI\\HASIL
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from app.paths import GANCI_LAIN

from .config import GanciSpec, SheetSpec
from .enhance import cached_mask, default_order, is_plain, prepare
from .item import GanciItem, list_images, process_image
from .layout import pack, write_sheet
from .qa import QaResult, choose
from .reviewer import composite, save_composite

CHOICES_FILE = "pilihan_manual.json"
SIZE_RE = __import__("re").compile(r"(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)")


def parse_size(text: str) -> tuple[float, float] | None:
    """'SHP-123_5x5' / 'foto_3x8' / '4,5 x 4,5' -> (w_cm, h_cm). Takes the LAST match."""
    m = SIZE_RE.findall(text or "")
    if not m:
        return None
    w, h = (float(v.replace(",", ".")) for v in m[-1])
    return (w, h) if 1 <= w <= 30 and 1 <= h <= 30 else None


def order_size(folder: Path) -> tuple[float, float] | None:
    f = folder / "ukuran.txt"
    if f.exists():
        s = parse_size(f.read_text(encoding="utf-8", errors="ignore"))
        if s:
            return s
    return parse_size(folder.name)


def spec_for(base: GanciSpec, size: tuple[float, float] | None) -> GanciSpec:
    from dataclasses import replace
    if not size:
        return base
    w, h = size
    return replace(base, max_area_mm2=w * h * 100, max_side_mm=max(base.max_side_mm, max(w, h) * 10 * 1.3))
FLAG_WORDS = ("dpi", "blur", "TIDAK dihapus", "terpisah")


@dataclass
class Decision:
    index: int
    image: Path
    item: GanciItem | None
    strategy: str = ""
    qa: QaResult | None = None
    alternatives: dict[str, GanciItem] = field(default_factory=dict)
    manual: bool = False
    error: str = ""

    @property
    def flags(self) -> list[str]:
        if self.item is None:
            return [self.error or "gagal"]
        if self.manual:
            return []  # designer already chose
        f = list(self.qa.flags if self.qa else [])
        f += [w for w in self.item.warnings if any(k in w for k in FLAG_WORDS)]
        return f

    @property
    def needs_human(self) -> bool:
        return bool(self.flags)


def decide(index: int, src: Path, out: Path, spec: GanciSpec, forced: str | None = None,
           build_all: bool = False, crop: list[float] | None = None) -> Decision:
    target_px = int(math.sqrt(spec.max_area_mm2) * 1.6 / 25.4 * spec.print_dpi)
    rgba, had_alpha, _ = prepare(src, target_px, spec.upscale)
    cands = default_order(rgba, had_alpha) if spec.remove_background else ["alpha"]
    if "box" not in cands and cands != ["alpha"]:
        cands = cands + ["box"]

    masks = {}
    for c in cands:
        if c in ("alpha", "box"):
            continue
        try:
            masks[c] = cached_mask(src, rgba, c)
        except Exception:
            masks[c] = None
    qa = choose(masks) if masks else QaResult(cands[0], 1.0, {cands[0]: 1.0})
    if masks and not is_plain(rgba) and not had_alpha:
        # All AI models can make the SAME mistake on photos (e.g. keep a table): never auto-pass photos.
        qa.flags.append("latar foto/ramai: wajib dicek manual (semua model bisa salah dengan cara yang sama)")

    def build(c: str) -> GanciItem | None:
        try:
            it = process_image(index, src, out / "items", spec, strategy=c, crop=crop if c == (forced or qa.chosen) else None)
        except Exception:
            return None
        png = composite(src, it.art_png, it.cut, (it.art_x_mm, it.art_y_mm), (it.box_w_mm, it.box_h_mm))
        save_composite(png, out / "review" / f"{index:02d}_{c}.png")
        return it

    order = ([forced] if forced else []) + [qa.chosen] + [c for c in cands if c not in (forced, qa.chosen)]
    alternatives: dict[str, GanciItem] = {}
    pick = None
    for c in order:
        if c is None or c in alternatives or (c not in ("alpha", "box") and masks.get(c) is None):
            continue
        it = build(c)
        if it is not None:
            alternatives[c] = it
            pick = pick or c
            probe = Decision(index, src, alternatives[pick], pick, qa, manual=forced == pick)
            if not probe.needs_human and not build_all:
                break  # confident: skip building alternatives (they are only for manual review)
    if pick is None:
        return Decision(index, src, None, error="semua metode gagal")
    d = Decision(index, src, alternatives[pick], pick, qa, alternatives, manual=forced is not None and forced == pick)
    return d


def _item_to_dict(it: GanciItem, base: Path) -> dict:
    """Paths are stored relative to the order's _output folder (the folder is moved after processing)."""
    import os
    from dataclasses import asdict
    d = asdict(it)
    d["source"] = os.path.relpath(it.source.resolve(), base.resolve())
    d["art_png"] = os.path.relpath(it.art_png.resolve(), base.resolve())
    return d


def item_from_dict(d: dict, base: Path) -> GanciItem:
    d = dict(d)
    d["source"], d["art_png"] = (base / d["source"]).resolve(), (base / d["art_png"]).resolve()
    d["cut"] = [[tuple(p) for p in poly] for poly in d["cut"]]
    d["hole_center"] = tuple(d["hole_center"])
    return GanciItem(**d)


def _log_qa(done_root: Path, order_id: str, decisions: list[Decision]):
    """Append to DESIGN/GANCI/HASIL/_log_qa.csv so the real error rate can be measured over time."""
    f = done_root / "_log_qa.csv"
    new = not f.exists()
    with f.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["waktu", "order", "item", "pilihan_otomatis", "pilihan_final", "kecocokan", "ditandai_cek", "diubah_manual"])
        for d in decisions:
            if d.qa is None or d.item is None:
                continue
            w.writerow([datetime.now().isoformat(timespec="seconds"), order_id, d.index, d.qa.chosen, d.strategy,
                        f"{d.qa.confidence:.3f}", int(bool(d.qa.flags)), int(d.manual and d.strategy != d.qa.chosen)])


def run_order(folder: Path, order_id: str | None = None, spec: GanciSpec | None = None,
              sheet: SheetSpec | None = None, use_corel: bool = True, log_root: Path | None = None) -> Path:
    spec, sheet = spec or GanciSpec(), sheet or SheetSpec()
    order_id = order_id or folder.name
    out = folder / "_output"
    images = list_images(folder)
    if not images:
        raise SystemExit(f"Tidak ada gambar di {folder} (order tuding masuk ke DESIGN\\TUDING\\ORDER)")
    choices = {}
    if (out / CHOICES_FILE).exists():
        choices = {int(k): v for k, v in json.loads((out / CHOICES_FILE).read_text(encoding="utf-8")).items()}

    # choices[i]: "strategy" | "?" (show all alternatives) | {"strategy", "crop":[t,b,l,r], "size":"WxH"}
    osize = order_size(folder)
    decisions, sizes = [], {}
    for i, img in enumerate(images, 1):
        c = choices.get(i)
        c = c if isinstance(c, dict) else {"strategy": c}
        strat = c.get("strategy")
        sub = parse_size(img.parent.name) if img.parent != folder else None  # sub-folder like '3x8'
        size = parse_size(c.get("size", "")) or parse_size(img.stem) or sub or osize
        sizes[i] = size
        d = decide(i, img, out, spec_for(spec, size), forced=None if strat in (None, "?") else strat,
                   build_all=(strat == "?"), crop=c.get("crop"))
        if strat == "?":
            d.qa.flags.append("diminta dicek ulang oleh desainer")
        if c.get("crop") or c.get("size"):
            d.manual = True
        decisions.append(d)

    size_txt = f"{osize[0]:g}x{osize[1]:g} cm (luas {osize[0] * osize[1]:g} cm2)" if osize else f"default luas {spec.max_area_mm2 / 100:.0f} cm2"
    lines = [f"Order {order_id}: {len(images)} gambar | ukuran {size_txt} | "
             f"offset {spec.cut_offset_mm} mm | lubang {spec.hole_diameter_mm} mm | lembar {sheet.width_mm:.0f}x{sheet.height_mm:.0f} mm",
             "Mode: 100% lokal (tanpa API). Item 'PERLU CEK' dipilih di menu 'G4. GANCI - Cek Manual'.", ""]
    for d in decisions:
        if d.item is None:
            lines.append(f"{d.index:02d} {d.image.relative_to(folder).as_posix()}: GAGAL - {d.error}")
            continue
        it = d.item
        status = "PERLU CEK DESAINER" if d.needs_human else ("OK (dipilih manual)" if d.manual else "OK")
        conf = f", kecocokan {d.qa.confidence:.0%}" if d.qa else ""
        tgt = sizes.get(d.index)
        tgt_txt = f" (target {tgt[0]:g}x{tgt[1]:g})" if tgt and tgt != osize else ""
        lines.append(f"{d.index:02d} {d.image.relative_to(folder).as_posix()}: {it.box_w_mm / 10:.1f}x{it.box_h_mm / 10:.1f} cm{tgt_txt}, metode={d.strategy}{conf} -> {status}")
        for fl in d.flags:
            lines.append(f"    alasan: {fl}")
        for w in it.warnings:
            if w not in d.flags:
                lines.append(f"    catatan: {w}")
        if d.qa and len(d.qa.scores) > 1:
            lines.append("    skor metode: " + ", ".join(f"{k} {v:.0%}" for k, v in sorted(d.qa.scores.items(), key=lambda x: -x[1])))

    # Save QA state for the manual check page.
    state = {"order": order_id, "items": [
        {"index": d.index, "image": d.image.relative_to(folder).as_posix(), "chosen": d.strategy, "auto": d.qa.chosen if d.qa else d.strategy,
         "needs_human": d.needs_human, "flags": d.flags, "alternatives": list(d.alternatives),
         "size": (f"{sizes[d.index][0]:g}x{sizes[d.index][1]:g}" if sizes.get(d.index) else ""),
         "result_cm": f"{d.item.box_w_mm / 10:.1f}x{d.item.box_h_mm / 10:.1f}",
         "crop": (choices.get(d.index) or {}).get("crop") if isinstance(choices.get(d.index), dict) else None}
        for d in decisions if d.item is not None]}
    out.mkdir(parents=True, exist_ok=True)
    (out / "qa_state.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")

    # Owner's rule: EVERY item goes into the one production CDR. Items that need a look are only
    # reported to the design team (PERLU_CEK.txt + pop-up) and marked "CEK" on the info layer.
    ready = [d.item for d in decisions if d.item is not None]
    pending = [d.item for d in decisions if d.item is not None and d.needs_human]
    pend_ix = {it.index for it in pending}
    for it in ready:
        it.label = f"{order_id}-{it.index:02d}" + (" CEK" if it.index in pend_ix else "")
    # Saved so several orders can later be combined onto full sheets (menu "Gabung Lembar").
    out.mkdir(parents=True, exist_ok=True)
    (out / "items.json").write_text(json.dumps({
        "order": order_id, "pending": len(pending),
        "items": [_item_to_dict(it, out) for it in ready]}, ensure_ascii=False), encoding="utf-8")
    marker = out / ".sudah_digabung"
    if marker.exists():  # re-processed order: must be combined again
        marker.unlink()
    lines.append("")
    from .run import proof_png
    for old in out.glob(f"{order_id}_*"):  # remove stale sheets from a previous run
        if old.suffix in (".svg", ".png", ".cdr") and old.is_file():
            try:
                old.unlink()
            except OSError:
                pass
    for n, placements in enumerate(pack(ready, sheet), 1):
        name = f"{order_id}_lembar{n}"
        svgs = write_sheet(placements, sheet, out, name, order_id)
        proof_png(placements, sheet, out / f"{name}_proof.png")
        lines.append(f"Lembar {n} (PRODUKSI): {len(placements)} ganci -> {name}_cetak.svg / _potong.svg / _proof.png")
        if use_corel:
            try:
                from .corel import build_cdr
                build_cdr(svgs, sheet.width_mm, sheet.height_mm, sheet.margin_mm, out / f"{name}.cdr")
                lines.append(f"   CorelDRAW: {name}.cdr")
            except Exception as e:
                lines.append(f"   CorelDRAW GAGAL: {e}")
    if pending:
        lines.append(f"{len(pending)} item PERLU CEK (sudah ikut di CDR, ditandai 'CEK'): cek di CorelDRAW atau menu "
                     f"'G4. GANCI - Cek Manual'.")
    need = sum(d.needs_human for d in decisions)
    summary = f"\nRingkasan: {len(decisions) - need} ganci siap, {need} ganci perlu dicek desainer."
    lines.append(summary)
    (out / "report.txt").write_text("\n".join(lines), encoding="utf-8")
    finalize(folder, order_id, decisions)
    if log_root:
        _log_qa(log_root, order_id, decisions)
    from . import enhance
    enhance._PREP_CACHE.clear()  # free memory: images/masks are only needed within one order
    enhance._MASK_CACHE.clear()
    import gc
    gc.collect()
    print("\n".join(lines))
    return out


def finalize(folder: Path, order_id: str, decisions=None):
    """Visible result = ONE folder with ONE CorelDRAW file (+ PERLU_CEK.txt when needed).
    Originals and working files stay (hidden) because the manual check page re-processes from them."""
    import ctypes
    out = folder / "_output"
    for old in folder.glob("*.cdr"):
        try:
            old.unlink()
        except OSError:
            pass
    sheets = sorted(out.glob(f"{order_id}_lembar*.cdr"))
    for n, c in enumerate(sheets, 1):
        shutil.copy2(c, folder / (f"{order_id}.cdr" if n == 1 else f"{order_id}_lembar{n}.cdr"))
    note = folder / "PERLU_CEK.txt"
    if decisions is not None:
        bad = [d for d in decisions if d.item is None or d.needs_human]
        if bad:
            txt = [f"ORDER {order_id}: {len(bad)} ganci perlu dicek desainer (SUDAH ikut di {order_id}.cdr,",
                   "ditandai 'CEK' di layer info). Perbaiki langsung di CorelDRAW, atau pakai menu G4 lalu Terapkan.", ""]
            for d in bad:
                txt.append(f"{d.index:02d} {d.image.relative_to(folder).as_posix()}"
                           + (" - GAGAL: " + str(d.error) if d.item is None else ""))
                txt += [f"    alasan: {f}" for f in d.flags]
            note.write_text("\n".join(txt), encoding="utf-8")
        elif note.exists():
            note.unlink()
    for p in folder.iterdir():  # hide everything except the result files
        if p.is_dir() or p.suffix.lower() not in (".cdr", ".txt"):
            try:
                ctypes.windll.kernel32.SetFileAttributesW(str(p), 0x02)
            except Exception:
                pass


def _notify(order_id: str, folder: Path):
    """Non-blocking pop-up for the design team when something needs a look."""
    note = folder / "PERLU_CEK.txt"
    if not note.exists():
        return
    import ctypes
    import threading
    msg = note.read_text(encoding="utf-8")[:1500]
    threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(
        0, msg, f"GANCI {order_id}: PERLU CEK", 0x40 | 0x40000), daemon=True).start()


def watch(inbox: Path, interval: int = 30, done: Path | None = None, name: str = "Agen Desain"):
    """Process every sub-folder that appears in inbox, then move it to the done folder."""
    done = done or inbox.parent / "done"
    done.mkdir(parents=True, exist_ok=True)
    lock = done / ".agent.lock"  # one watcher per inbox/done pair
    try:
        fd = os.open(lock, os.O_CREAT | os.O_RDWR)
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(str(lock), 0x02)
        except Exception:
            pass
        import msvcrt
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError:
        print(f"{name} sudah berjalan di jendela lain. Jendela ini ditutup.")
        return
    print(f"[{name}] memantau {inbox} setiap {interval} detik, hasil ke {done}. Tutup jendela untuk berhenti.")
    while True:
        for folder in sorted(p for p in inbox.iterdir() if p.is_dir()):
            if not list_images(folder):
                continue
            age = time.time() - max(f.stat().st_mtime for f in folder.iterdir())
            if age < 20:  # still being copied
                continue
            try:
                run_order(folder, log_root=done)
                target = done / folder.name
                if target.exists():
                    target = done / f"{folder.name}_{datetime.now():%Y%m%d_%H%M%S}"
                shutil.move(str(folder), str(target))
                finalize(target, folder.name)
                _notify(folder.name, target)
            except Exception as e:
                print(f"[{folder.name}] gagal: {e}")
        time.sleep(interval)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path, nargs="?")
    ap.add_argument("--order-id")
    ap.add_argument("--watch", type=Path)
    ap.add_argument("--done", type=Path, help="folder hasil (default: sebelah inbox)")
    ap.add_argument("--name", help="nama agen tambahan, mis. TokoA -> DESIGN\\GANCI\\AGEN_LAIN\\TokoA\\ORDER dan HASIL")
    ap.add_argument("--no-corel", action="store_true")
    a = ap.parse_args()
    if a.name:
        base = GANCI_LAIN / a.name
        (base / "ORDER").mkdir(parents=True, exist_ok=True)
        watch(base / "ORDER", done=base / "HASIL", name=f"Agen Desain {a.name}")
    elif a.watch:
        a.watch.mkdir(parents=True, exist_ok=True)
        watch(a.watch, done=a.done)
    elif a.folder:
        run_order(a.folder, a.order_id, use_corel=not a.no_corel)
    else:
        ap.error("beri FOLDER order atau --watch INBOX")


if __name__ == "__main__":
    main()
