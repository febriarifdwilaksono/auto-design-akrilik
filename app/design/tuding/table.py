"""Simple order table for tuding: INVOICE | TEMPLATE | MODEL | NAMA | PCS.

Accepted files in DESIGN\\TUDING\\ORDER: .xlsx (first sheet), .csv, or .txt with columns separated by
tab, '|', ';' or ','. The header row is optional (columns are then taken in the order above).
One file may contain many invoices; empty INVOICE/TEMPLATE cells repeat the value above, so an
operator only types them once per invoice.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from .core import MAX_WORDS, TudingOrder, norm_thickness

COLS = ["invoice", "template", "model", "nama", "pcs", "ketebalan", "catatan"]
ALIASES = {
    "invoice": ["invoice", "no invoice", "no. invoice", "no pesanan", "no. pesanan", "order", "order id", "pesanan"],
    "template": ["template", "jenis", "produk"],
    "model": ["model", "varian", "variasi"],
    "nama": ["nama", "name", "nama di tuding", "tulisan"],
    "pcs": ["pcs", "jumlah", "qty", "jml", "total pcs", "pcs (total order)", "total"],
    "ketebalan": ["ketebalan", "tebal", "tebal akrilik", "thickness", "mm"],
    "catatan": ["catatan", "note", "notes", "keterangan", "catatan printing", "catatan untuk printing"],
}


@dataclass
class TableResult:
    orders: dict[str, TudingOrder] = field(default_factory=dict)   # invoice -> order
    errors: list[str] = field(default_factory=list)                # file-level problems


def _rows_from_file(path: Path) -> list[list[str]]:
    if path.suffix.lower() == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows = [["" if v is None else str(v).strip() for v in r] for r in ws.iter_rows(values_only=True)]
        wb.close()
        return rows
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    sample = next((l for l in text.splitlines() if l.strip()), "")
    delim = next((d for d in ("\t", "|", ";", ",") if d in sample), "\t")
    return [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter=delim)]


def _header_map(row: list[str]) -> dict[str, int] | None:
    low = [re.sub(r"\s+", " ", c.lower().strip()) for c in row]
    m = {}
    for key, names in ALIASES.items():
        for i, c in enumerate(low):
            if c in names:
                m[key] = i
                break
    return m if {"invoice", "model", "nama"} <= m.keys() else None


def is_table_file(path: Path) -> bool:
    """Tables are .xlsx/.csv, or .txt files that do NOT use the old 'template:' line format."""
    if path.suffix.lower() in (".xlsx", ".csv"):
        return True
    if path.suffix.lower() == ".txt":
        head = path.read_text(encoding="utf-8-sig", errors="replace")[:500].lower()
        return "template:" not in head and "template =" not in head
    return False


def parse_table(path: Path) -> TableResult:
    res = TableResult()
    rows = [r for r in _rows_from_file(path) if any(c for c in r)]
    if not rows:
        res.errors.append("file kosong")
        return res
    hmap = _header_map(rows[0])
    if hmap:
        rows = rows[1:]
    else:
        hmap = {k: i for i, k in enumerate(COLS)}
    last_inv, last_tpl, last_thick = "", "", ""
    for n, r in enumerate(rows, 2 if hmap else 1):
        get = lambda k: (r[hmap[k]].strip() if k in hmap and hmap[k] < len(r) else "")
        inv = get("invoice") or last_inv
        tpl = get("template") or (last_tpl if inv == last_inv else "")
        model, nama, pcs_raw = get("model").upper(), re.sub(r"\s+", " ", get("nama")), get("pcs")
        thick = norm_thickness(get("ketebalan")) or (last_thick if inv == last_inv else "")
        note = get("catatan")
        if not inv:
            res.errors.append(f"baris {n}: invoice kosong")
            continue
        order = res.orders.setdefault(inv, TudingOrder(tpl, []))
        if tpl and not order.template:
            order.template = tpl
        last_inv, last_tpl, last_thick = inv, tpl or last_tpl, thick
        if note and note not in order.notes:
            order.notes.append(note)
        # PCS = marker of the invoice's TOTAL pieces (for the UV print team), typed once per invoice.
        if pcs_raw:
            try:
                pcs = int(float(pcs_raw.replace(",", ".")))
                if order.pcs_total is None:
                    order.pcs_total = pcs
                elif pcs != order.pcs_total:
                    order.errors.append(f"baris {n}: PCS {pcs} berbeda dengan PCS invoice ini ({order.pcs_total})")
            except ValueError:
                order.errors.append(f"baris {n}: PCS '{pcs_raw}' bukan angka")
        if not (model or nama):
            continue  # row with only invoice/PCS filled
        order.rows += 1
        m = re.fullmatch(r"(?:MODEL\s*)?([A-Z])", model)
        if not m:
            order.errors.append(f"baris {n}: model '{get('model')}' tidak valid (isi huruf A, B, C, ...)")
            continue
        if not nama:
            order.errors.append(f"baris {n}: nama kosong")
            continue
        if len(nama.split()) > MAX_WORDS:
            order.errors.append(f"baris {n}: '{nama}' lebih dari {MAX_WORDS} kata -> tidak diproduksi")
            continue
        if not thick:
            order.errors.append(f"baris {n}: KETEBALAN kosong untuk '{nama}' -> tetap diproduksi, wajib dicek")
        order.add(m.group(1), nama, thick)  # one row = one tuding
    for inv, o in res.orders.items():
        if not o.template:
            o.errors.append("kolom TEMPLATE kosong untuk invoice ini")
        if o.pcs_total is None:
            o.errors.append(f"PCS (total pesanan) belum diisi; ada {o.rows} nama")
        elif o.pcs_total != o.rows:
            o.errors.append(f"jumlah nama ({o.rows}) tidak sama dengan PCS pesanan ({o.pcs_total}) - cek pesanan")
    return res


def write_template_xlsx(path: Path, templates: list[str], examples: bool = True):
    """Excel form for operators: header, dropdowns for TEMPLATE and MODEL, example rows."""
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ORDER TUDING"
    head = ["INVOICE", "TEMPLATE", "MODEL", "NAMA", "KETEBALAN", "PCS (total order)", "CATATAN"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2F6FED")
        c.alignment = Alignment(horizontal="center")
    tpl = templates[0] if templates else "RMUV19"
    if examples:
        for row in [["INV-0001", tpl, "A", "Budi", "3mm", 3, "warna dibuat lebih terang"],
                    ["", "", "A", "Rizky", "", "", ""], ["", "", "B", "Siti Aisyah", "2mm", "", ""],
                    ["INV-0002", tpl, "C", "Zahra", "3mm", 1, ""]]:
            ws.append(row)
    for col, w in zip("ABCDEFG", (18, 16, 8, 26, 12, 17, 40)):
        ws.column_dimensions[col].width = w
    if templates:
        dv = DataValidation(type="list", formula1='"' + ",".join(templates) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add("B2:B1000")
    dvm = DataValidation(type="list", formula1='"' + ",".join("ABCDEFGHIJKL") + '"', allow_blank=True)
    ws.add_data_validation(dvm)
    dvm.add("C2:C1000")
    dvt = DataValidation(type="list", formula1='"2mm,3mm"', allow_blank=True)
    ws.add_data_validation(dvt)
    dvt.add("E2:E1000")
    dvp = DataValidation(type="whole", operator="between", formula1="1", formula2="500", allow_blank=True)
    ws.add_data_validation(dvp)
    dvp.add("F2:F1000")
    ws.freeze_panes = "A2"
    info = wb.create_sheet("PETUNJUK")
    for line in [
        "CARA ISI ORDER TUDING",
        "1 baris = 1 tuding (1 nama). Nama yang sama 2x = tulis 2 baris.",
        "INVOICE, TEMPLATE dan PCS cukup diisi di baris pertama tiap invoice (baris bawahnya boleh kosong).",
        "PCS = TOTAL tuding dalam invoice itu (penanda untuk bagian print UV). Agen mengecek jumlah nama = PCS.",
        "KETEBALAN = 2mm / 3mm. Diisi di baris pertama; baris bawahnya ikut, kecuali diisi beda.",
        "CATATAN = pesan desain ke printing (opsional). Ditaruh di bawah tuding, tidak ikut dicetak.",
        "MODEL = huruf model di template (A, B, C, ...).",
        f"NAMA maksimal {MAX_WORDS} kata, ditulis persis seperti pesanan.",
        "Simpan file, lalu taruh di folder DESIGN\\TUDING\\ORDER. Agen membuat 1 hasil per invoice.",
    ]:
        info.append([line])
    info.column_dimensions["A"].width = 95
    info["A1"].font = Font(bold=True)
    wb.save(path)


def template_codes(folder: Path) -> list[str]:
    """Short template codes for the dropdown, e.g. 'RMUV10-TUDING NGAJI REV.2.cdr' -> 'RMUV10'."""
    out = set()
    for f in folder.glob("*.cdr"):
        if f.name.lower().startswith("backup_of"):  # CorelDRAW auto-backup files
            continue
        m = re.match(r"[A-Za-z]+\d+", f.stem)
        out.add((m.group(0) if m else f.stem).upper())
    return sorted(out)


def new_order_form(inbox: Path, template_dir: Path) -> Path:
    """Blank Excel form placed straight in DESIGN\\TUDING\\ORDER and opened. The agent waits while Excel has it open."""
    from datetime import datetime
    inbox.mkdir(parents=True, exist_ok=True)
    p = inbox / f"ORDER_TUDING_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    write_template_xlsx(p, template_codes(template_dir), examples=False)
    import os
    os.startfile(p)
    return p


if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    from app.paths import TUDING_ORDER, TUDING_TEMPLATE
    print(new_order_form(root / TUDING_ORDER, root / TUDING_TEMPLATE))
