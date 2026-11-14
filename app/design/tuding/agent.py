"""Agen Tuding: separate from the keychain agent. 100% local (CorelDRAW templates).

Inbox DESIGN\\TUDING\\ORDER accepts, per order, either:
  - a text file  ORDER\\INV-123.txt            (order id = file name), or
  - a folder     ORDER\\INV-123\\tuding.txt
Results go to DESIGN\\TUDING\\HASIL\\<order>\\ : <order>_TUDING.cdr, proof PNG(s), report.txt,
plus a copy of the order list.

Usage:
  .venv\\Scripts\\python.exe -m app.design.tuding.agent --watch DESIGN\\TUDING\\ORDER --done DESIGN\\TUDING\\HASIL
  .venv\\Scripts\\python.exe -m app.design.tuding.agent FILE_OR_FOLDER
"""
from __future__ import annotations

import argparse
import os
import shutil
import time
from datetime import datetime
from pathlib import Path

from app.paths import TUDING_HASIL

from .core import TudingOrder, build, combine, parse_order
from .table import is_table_file, parse_table
from .text import is_block_text, parse_block_text

TABLE_EXT = (".xlsx", ".csv", ".txt")


def save_order_txt(order: TudingOrder, path: Path, invoice: str = ""):
    """Record of exactly what was produced, in the copy-paste block format (can be re-submitted)."""
    out = [f"INVOICE: {invoice or path.parent.name}", f"TEMPLATE: {order.template}"]
    if order.pcs_total is not None:
        out.append(f"PCS: {order.pcs_total}")
    out += [f"CATATAN: {n}" for n in order.notes] or ["CATATAN: -"]
    out += [f"{m} | {n} | {order.thickness_of(i) or '?'}" for i, (m, n) in enumerate(order.lines)]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def run_tuding(order_file: Path | TudingOrder, out_dir: Path, order_id: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    order = order_file if isinstance(order_file, TudingOrder) else parse_order(order_file)
    lines = [f"Order tuding {order_id} | {datetime.now():%d-%m-%Y %H:%M}", ""]
    lines += [f"  PERLU CEK: {e}" for e in order.errors]
    try:
        tlines, _ = build(order, out_dir, order_id)
    except Exception as e:
        tlines = [f"TUDING GAGAL: {e}"]
    lines += tlines
    need = sum("PERLU CEK" in x or "GAGAL" in x for x in lines)
    lines.append("")
    lines.append(f"Ringkasan: {need} baris perlu dicek." if need else "Ringkasan: semua OK, siap produksi.")
    (out_dir / "report.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return out_dir


def _stable(p: Path, seconds: int = 15) -> bool:
    files = [p] if p.is_file() else list(p.rglob("*"))
    return all(time.time() - f.stat().st_mtime >= seconds for f in files if f.exists())


def _open_in_excel(p: Path) -> bool:
    """Excel keeps a '~$...' lock file next to an open workbook (first 2 chars may be dropped)."""
    if not p.is_file():
        return False
    return any(l.name.startswith("~$") and (l.name[2:] == p.name or l.name[2:] == p.name[2:])
               for l in p.parent.glob("~$*"))


def _target(done: Path, order_id: str) -> Path:
    t = done / order_id
    return t if not t.exists() else done / f"{order_id}_{datetime.now():%Y%m%d_%H%M%S}"


def _process_one(entry: Path, order_id: str, order_file: Path, done: Path):
    target = _target(done, order_id)
    target.mkdir(parents=True)
    shutil.copy2(order_file, target / "tuding.txt")
    run_tuding(target / "tuding.txt", target, order_id)
    entry.unlink() if entry.is_file() else shutil.rmtree(entry)


def process_table(path: Path, done: Path) -> list[Path]:
    """One copy-paste text block file or Excel/CSV/text table -> one result folder per invoice."""
    res = parse_block_text(path) if is_block_text(path) else parse_table(path)
    outs = []
    summary = [f"Input: {path.name} | {datetime.now():%d-%m-%Y %H:%M}", ""]
    summary += [f"PERLU CEK: {e}" for e in res.errors]
    for inv, order in res.orders.items():
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in inv)
        target = _target(done, safe)
        target.mkdir(parents=True)
        save_order_txt(order, target / "tuding.txt", inv)
        run_tuding(order, target, safe)
        rep = (target / "report.txt").read_text(encoding="utf-8")
        status = "perlu cek" if "PERLU CEK" in rep or "GAGAL" in rep else "OK"
        summary.append(f"{inv}: {len(order.lines)} pcs dipesan -> {target.name} ({status})")
        outs.append(target)
    arch = done / "_input_diproses"
    arch.mkdir(parents=True, exist_ok=True)
    stamp = f"{datetime.now():%Y%m%d_%H%M%S}"
    cdrs = [c for t in outs for c in sorted(t.glob("*_TUDING_*.cdr")) if not c.name.startswith("Backup_of")]
    if cdrs:
        try:
            all_cdr = combine(cdrs, done / "_SEMUA_ORDER" / f"{stamp}_SEMUA_ORDER_{len(outs)}invoice.cdr")
            summary.append(f"\nSEMUA ORDER JADI 1 FILE: {all_cdr}")
        except Exception as e:
            summary.append(f"\nPERLU CEK: gagal membuat file gabungan: {e}")
    shutil.move(str(path), str(arch / f"{stamp}_{path.name}"))
    (arch / f"{stamp}_{path.stem}_ringkasan.txt").write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))
    return outs


def watch(inbox: Path, done: Path, interval: int = 20):
    inbox.mkdir(parents=True, exist_ok=True)
    done.mkdir(parents=True, exist_ok=True)
    lock = done / ".agent.lock"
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
        print("Agen Tuding sudah berjalan di jendela lain. Jendela ini ditutup.")
        return
    print(f"[Agen Tuding] memantau {inbox} setiap {interval} detik, hasil ke {done}. Tutup jendela untuk berhenti.")
    print("Terima: Excel/CSV/teks tabel (INVOICE | TEMPLATE | MODEL | NAMA | PCS) atau file 'template:' lama.")
    while True:
        for entry in sorted(inbox.iterdir()):
            if entry.name.startswith((".", "_", "~")):
                continue
            try:
                if _open_in_excel(entry) or not _stable(entry):
                    continue
                if entry.is_file() and (is_block_text(entry) or
                                        (entry.suffix.lower() in TABLE_EXT and is_table_file(entry))):
                    process_table(entry, done)
                elif entry.is_file() and entry.suffix.lower() == ".txt":
                    _process_one(entry, entry.stem, entry, done)
                elif entry.is_dir() and (entry / "tuding.txt").exists():
                    _process_one(entry, entry.name, entry / "tuding.txt", done)
            except PermissionError:
                pass  # file still open in Excel: try again next round
            except Exception as e:
                print(f"[{entry.name}] gagal: {e}")
        time.sleep(interval)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--watch", type=Path)
    ap.add_argument("--done", type=Path, default=TUDING_HASIL)
    a = ap.parse_args()
    if a.watch:
        watch(a.watch, a.done)
    elif a.path and a.path.is_file() and (is_block_text(a.path) or is_table_file(a.path)):
        process_table(a.path, a.done)
    elif a.path:
        f = a.path / "tuding.txt" if a.path.is_dir() else a.path
        oid = a.path.name if a.path.is_dir() else a.path.stem
        run_tuding(f, a.done / oid, oid)
    else:
        ap.error("beri FILE/FOLDER order atau --watch DESIGN\\TUDING\\ORDER")


if __name__ == "__main__":
    main()
