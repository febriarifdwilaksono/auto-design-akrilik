"""Copy-paste text format for tuding orders (several invoices per file).

    INVOICE: INV-001
    TEMPLATE: RMUV19
    KETEBALAN: 3mm
    PCS: 3
    CATATAN: warna dibuat lebih terang
    A | Budi
    A | Rizky
    B | Siti Aisyah | 2mm          <- optional thickness for this line only

    INVOICE: INV-002
    ...

Accepted separators between model and name: | : - . , ; or just a space ("A Budi").
Header words are case-insensitive; "NO INVOICE", "TEBAL", "JUMLAH", "NOTE" also work.
"""
from __future__ import annotations

import re
from pathlib import Path

from .tuding import MAX_WORDS, TudingOrder, norm_thickness
from .tuding_table import TableResult

HEAD = {
    "invoice": r"(?:no\.?\s*)?(?:invoice|inv|pesanan|order)",
    "template": r"template",
    "ketebalan": r"(?:ketebalan|tebal)",
    "pcs": r"(?:pcs|jumlah|total|qty)",
    "catatan": r"(?:catatan|note|keterangan)",
}
HEAD_RE = re.compile(r"(?i)^\s*(" + "|".join(f"(?P<{k}>{v})" for k, v in HEAD.items()) + r")\s*[:=]\s*(?P<val>.*)$")
ITEM_RE = re.compile(r"(?i)^\s*(?:model\s*)?([A-Z])\s*(?:[|:;,.\-]\s*|\s+)(.+?)\s*$")


def is_block_text(path: Path) -> bool:
    if path.suffix.lower() != ".txt":
        return False
    head = path.read_text(encoding="utf-8-sig", errors="replace")[:2000]
    return re.search(r"(?im)^\s*(?:no\.?\s*)?(?:invoice|inv)\s*[:=]", head) is not None


def parse_block_text(path: Path) -> TableResult:
    res = TableResult()
    cur: TudingOrder | None = None
    cur_inv = ""
    default_thick = ""
    for n, raw in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//", "---", "===")):
            continue
        m = HEAD_RE.match(line)
        if m:
            key = next(k for k in HEAD if m.group(k))
            val = m.group("val").strip()
            if key == "invoice":
                if not val:
                    res.errors.append(f"baris {n}: INVOICE kosong")
                    cur = None
                    continue
                cur_inv = val
                cur = res.orders.setdefault(val, TudingOrder("", []))
                default_thick = ""
            elif cur is None:
                res.errors.append(f"baris {n}: '{line}' muncul sebelum INVOICE")
            elif key == "template":
                cur.template = val
            elif key == "ketebalan":
                default_thick = norm_thickness(val)
            elif key == "pcs":
                try:
                    cur.pcs_total = int(float(val.replace(",", ".")))
                except ValueError:
                    if val:
                        cur.errors.append(f"baris {n}: PCS '{val}' bukan angka")
            elif key == "catatan" and val and val != "-":
                cur.notes.append(val)
            continue
        if cur is None:
            res.errors.append(f"baris {n}: '{line}' muncul sebelum INVOICE")
            continue
        m = ITEM_RE.match(line)
        if not m:
            cur.errors.append(f"baris {n}: tidak dikenali '{line}' (format: A | Nama)")
            cur.rows += 1
            continue
        letter, rest = m.group(1).upper(), m.group(2)
        parts = [p.strip() for p in rest.split("|")]
        name = re.sub(r"\s+", " ", parts[0])
        thick = norm_thickness(parts[1]) if len(parts) > 1 and parts[1] else default_thick
        cur.rows += 1
        if not name:
            cur.errors.append(f"baris {n}: nama kosong")
        elif len(name.split()) > MAX_WORDS:
            cur.errors.append(f"baris {n}: '{name}' lebih dari {MAX_WORDS} kata -> tidak diproduksi")
        else:
            if not thick:
                cur.errors.append(f"baris {n}: KETEBALAN kosong untuk '{name}' -> tetap diproduksi, wajib dicek")
            cur.add(letter, name, thick)
    for inv, o in res.orders.items():
        if not o.template:
            o.errors.append("TEMPLATE belum diisi untuk invoice ini")
        if o.pcs_total is None:
            o.errors.append(f"PCS (total pesanan) belum diisi; ada {o.rows} nama")
        elif o.pcs_total != o.rows:
            o.errors.append(f"jumlah nama ({o.rows}) tidak sama dengan PCS pesanan ({o.pcs_total}) - cek pesanan")
    if not res.orders and not res.errors:
        res.errors.append("tidak ada INVOICE di file ini")
    return res


TEMPLATE_TEXT = """# TEMPLATE ORDER TUDING (tinggal copas)
# 1. Salin blok di bawah, ganti isinya. Untuk invoice lain, salin blok lagi di bawahnya.
# 2. 1 baris nama = 1 tuding. Format: MODEL | NAMA   (maks 2 kata)
#    Ketebalan beda untuk 1 nama: MODEL | NAMA | 2mm
# 3. Simpan sebagai file .txt di folder ORDER_TUDING. Baris diawali # diabaikan.

INVOICE: INV-001
TEMPLATE: RMUV19
KETEBALAN: 3mm
PCS: 3
CATATAN: -
A | Budi
A | Rizky
B | Siti Aisyah | 2mm

INVOICE: INV-002
TEMPLATE: RMUV10
KETEBALAN: 2mm
PCS: 1
CATATAN: warna dibuat lebih terang
C | Zahra
"""
