"""Tuding UV (name sticks) from CorelDRAW templates. 100% local.

Order file `tuding.txt` in the order folder (one line per piece):

    template: RMUV19
    A | Budi Santoso
    A | Siti Aisyah
    B | Rizky

Model letters follow "MODEL A/B/..." labels in the template when present, otherwise the
sticks are lettered left-to-right (top row first). The template's "NAMA" text is replaced
exactly as written (no spelling changes); long names are shrunk to fit the name box.
"""
from __future__ import annotations

import re
import string
from dataclasses import dataclass, field
from pathlib import Path

from app.paths import ROOT, TUDING_TEMPLATE

CDR_MM = 3
LABEL_H_MM = 2.6   # physical height of the "0004 3mm" label under every stick
TEXT, GROUP, CURVE, RECT = 6, 7, 3, 1
TEMPLATE_DIR = ROOT / TUDING_TEMPLATE
MIN_FONT_RATIO = 0.55  # below this the name is hard to read -> flag for check
MAX_WORDS = 2          # shop rule: names are at most 2 words


def norm_thickness(v: str) -> str:
    """'3', '3 mm', '3MM', '3,0' -> '3mm'. Empty stays empty."""
    v = (v or "").strip().lower().replace(",", ".")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(mm)?", v)
    if not m:
        return v
    n = float(m.group(1))
    return f"{n:g}mm"


@dataclass
class TudingOrder:
    template: str
    lines: list[tuple[str, str]]          # (model letter, name)
    errors: list[str] = field(default_factory=list)
    pcs_total: int | None = None           # marker from the order sheet: total pieces in this invoice
    rows: int = 0                          # name rows written for this invoice (valid or not)
    thick: list[str] = field(default_factory=list)   # acrylic thickness per line, e.g. "3mm" ("" = unknown)
    notes: list[str] = field(default_factory=list)   # notes from design to printing
    thick_summary: dict = field(default_factory=dict)  # all thicknesses of the invoice -> pcs

    def add(self, letter: str, name: str, thickness: str = ""):
        self.lines.append((letter, name))
        self.thick.append(thickness)

    def thickness_of(self, i: int) -> str:
        return self.thick[i] if i < len(self.thick) else ""


def parse_order(path: Path) -> TudingOrder:
    """Text format:
        template: RMUV19
        ketebalan: 3mm          (optional, default for all lines)
        catatan: warna dibuat lebih terang   (optional, may repeat)
        A | Budi
        B | Zahra | 2mm         (optional thickness per line)
    """
    order = TudingOrder("", [])
    default_thick = ""
    for n, raw in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"(?i)template\s*[:=]\s*(.+)$", line)
        if m:
            order.template = m.group(1).strip()
            continue
        m = re.match(r"(?i)(?:ketebalan|tebal)\s*[:=]\s*(.+)$", line)
        if m:
            default_thick = norm_thickness(m.group(1))
            continue
        m = re.match(r"(?i)(?:catatan|note|keterangan)\s*[:=]\s*(.+)$", line)
        if m:
            order.notes.append(m.group(1).strip())
            continue
        m = re.match(r"(?i)(?:model\s*)?([A-Z])\s*[|:;,\-]\s*([^|]+?)\s*(?:\|\s*(.+))?$", line)
        if m and m.group(2).strip():
            order.add(m.group(1).upper(), m.group(2).strip(), norm_thickness(m.group(3) or default_thick))
        else:
            order.errors.append(f"baris {n} tidak dikenali: '{line}' (format: A | Nama)")
    if not order.template:
        order.errors.append("baris 'template: NAMA_TEMPLATE' belum ada")
    return order


def find_template(name: str) -> Path | None:
    if not TEMPLATE_DIR.exists():
        return None
    files = sorted(f for f in TEMPLATE_DIR.glob("*.cdr") if not f.name.lower().startswith("backup_of"))
    key = name.lower().replace(" ", "")
    for f in files:
        if f.stem.lower().replace(" ", "") == key:
            return f
    for f in files:
        if f.stem.lower().replace(" ", "").startswith(key):
            return f
    return None


@dataclass
class Unit:
    letter: str
    shapes: list            # top-level COM shapes belonging to this stick
    name_text: object       # COM text shape "NAMA"
    left: float
    right: float
    top: float
    bottom: float
    rng_left: float = 0.0    # bounding box of all shapes of the unit, same frame as left/top
    rng_top: float = 0.0
    label: tuple = ()        # name label box (cx, cy, w, h) measured in the template frame


def _walk(shape):
    """The shape itself plus everything nested inside groups."""
    yield shape
    if shape.Type == GROUP:
        for i in range(1, shape.Shapes.Count + 1):
            yield from _walk(shape.Shapes.Item(i))


def _is_nama(s) -> bool:
    return s.Type == TEXT and s.Text.Story.Text.strip().upper() == "NAMA"


def _overlap(a0, a1, b0, b1) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def analyse(page) -> tuple[list[Unit], list[str]]:
    """Split a template page into model units around each 'NAMA' text."""
    shapes = [page.Shapes.Item(i) for i in range(1, page.Shapes.Count + 1)]
    # "NAMA" may be top-level (RMUV19) or nested inside the model's group (RMUV10).
    names = [n for top in shapes for n in _walk(top) if _is_nama(n)]
    labels = []  # "A" / "MODEL A" texts: a letter above the stick, or a "MODEL X" label beside it
    for s in shapes:
        if s.Type == TEXT:
            m = re.fullmatch(r"(?i)\s*(?:model\s*)?([A-Z])\s*", s.Text.Story.Text)
            if m:
                labels.append((m.group(1).upper(), s.CenterX, s.CenterY))
    notes = []
    if not names:
        return [], ["template tidak punya teks 'NAMA' yang bisa diedit (kemungkinan sudah jadi kurva)"]
    # Tall outlines = stick bodies; a unit is every shape overlapping the tallest outline around a NAMA.
    tall = [s for s in shapes if s.Type in (CURVE, GROUP, RECT) and s.SizeHeight > 3 * s.SizeWidth and s.SizeHeight > 40]
    units = []
    for nm in names:
        cx, cy = nm.CenterX, nm.CenterY
        body = [t for t in tall if t.LeftX <= cx <= t.RightX and t.BottomY <= cy <= t.TopY]
        if not body:
            notes.append("ada 'NAMA' tanpa badan stik, dilewati")
            continue
        outer = max(body, key=lambda t: t.SizeWidth * t.SizeHeight)
        l, r, b, t = outer.LeftX, outer.RightX, outer.BottomY, outer.TopY
        mine = []
        for s in shapes:
            if s.Type == TEXT and not _is_nama(s):
                if re.fullmatch(r"(?i)\s*(?:model\s*)?[A-Z]\s*", s.Text.Story.Text) or s.SizeWidth > (r - l) * 2:
                    continue  # labels / titles are not part of the product
            w = max(1e-6, s.RightX - s.LeftX)
            inside_x = _overlap(s.LeftX, s.RightX, l - 1, r + 1) / w
            if inside_x > 0.6 and _overlap(s.BottomY, s.TopY, b - 1, t + 1) > 0:
                mine.append(s)
        units.append(Unit("", mine, nm, l, r, t, b,
                          min(s.LeftX for s in mine) if mine else l, max(s.TopY for s in mine) if mine else t))
    # Letters: nearest MODEL label on the same row, else reading order.
    units.sort(key=lambda u: (-round(u.top / 20), u.left))
    used = set()
    for u in units:
        mid_x, w = (u.left + u.right) / 2, u.right - u.left
        cand = []
        for L, lx, ly in labels:
            if L in used:
                continue
            if abs(lx - mid_x) <= w and u.top - 2 <= ly <= u.top + 80:       # letter written above the stick
                cand.append((abs(lx - mid_x) + (ly - u.top) * 0.05, L))
            elif u.bottom - 5 <= ly <= u.top + 5 and lx > u.right:            # "MODEL X" label beside it
                cand.append((100 + abs(ly - (u.top + u.bottom) / 2) + abs(lx - u.right) * 0.2, L))
        if cand:
            u.letter = min(cand)[1]
            used.add(u.letter)
    if units and not any(u.letter for u in units):
        notes.append("tidak ada huruf penanda model di template, huruf dihitung dari kiri")
    # Measure label boxes now, in the template page's own frame (coordinates read later while another
    # page is active are shifted).
    for u in units:
        u.label = _label_box(u)
    free = iter([c for c in string.ascii_uppercase if c not in used])
    for u in units:
        if not u.letter:
            u.letter = next(free)
    return units, notes


PAD_RATIO = 0.14  # equal margin on all four sides = 14% of the label's short side


def _fit_name(txt, name: str, box: tuple[float, float, float, float]) -> float:
    """Put the name in the label box: shrink only when too big, then centre it so the
    margins left/right and top/bottom are equal. box = (center_x, center_y, width, height).
    Returns the scale used (1.0 = original font size)."""
    cx, cy, bw, bh = box
    story = txt.Text.Story
    base = story.Size
    story.Text = name
    pad = PAD_RATIO * min(bw, bh)
    pad_w = max(pad, 0.07 * bw) if bw > bh else pad   # a little extra room at both ends of a long label
    pad_h = max(pad, 0.07 * bh) if bh > bw else pad
    avail_w, avail_h = max(0.1, bw - 2 * pad_w), max(0.1, bh - 2 * pad_h)
    # SizeWidth/SizeHeight are the page-axis bounding box, so rotation is already accounted for.
    ratio = min(1.0, avail_w / max(txt.SizeWidth, 1e-6), avail_h / max(txt.SizeHeight, 1e-6))
    if ratio < 0.999:
        try:
            story.Size = base * ratio
        except Exception:
            # Text inside a copied group can refuse a font-size change: scale the text object
            # proportionally instead (same visual result, characters keep their proportions).
            txt.Stretch(ratio, ratio, True)
        # Font metrics are not perfectly linear: correct any small overshoot.
        over = max(txt.SizeWidth / avail_w, txt.SizeHeight / avail_h)
        if over > 1.001:
            txt.Stretch(1 / over, 1 / over, True)
            ratio /= over
    # Centre with a relative move (setting CenterX/Y directly uses a different frame on new pages).
    txt.Move(cx - (txt.LeftX + txt.RightX) / 2, cy - (txt.BottomY + txt.TopY) / 2)
    return ratio


def build(order: TudingOrder, out_dir: Path, order_id: str, sheet_w: float = 900, sheet_h: float = 600,
          margin: float = 10, gap: float = 4) -> tuple[list[str], list[Path]]:
    """Create production files. 2mm and 3mm are different acrylic sheets, so every thickness gets its
    own CDR file (e.g. INV-1_TUDING_2mm_2pcs.cdr and INV-1_TUDING_3mm_2pcs.cdr)."""
    groups: dict[str, list[int]] = {}
    for i in range(len(order.lines)):
        groups.setdefault(order.thickness_of(i), []).append(i)
    summary = {t: len(ix) for t, ix in sorted(groups.items(), key=lambda kv: (kv[0] == "", kv[0]))}
    if len(groups) <= 1:
        order.thick_summary = summary
        return _build_one(order, out_dir, order_id, sheet_w, sheet_h, margin, gap)
    all_lines: list[str] = []
    files: list[Path] = []
    for th in summary:
        sub = TudingOrder(order.template, [order.lines[i] for i in groups[th]], [],
                          order.pcs_total, len(groups[th]), [th] * len(groups[th]), list(order.notes), summary)
        all_lines.append(f"--- KETEBALAN {th or 'BELUM DIISI'} ---")
        ls, fs = _build_one(sub, out_dir, order_id, sheet_w, sheet_h, margin, gap)
        all_lines += ls
        files += fs
    return all_lines, files


def _build_one(order: TudingOrder, out_dir: Path, order_id: str, sheet_w: float = 900, sheet_h: float = 600,
               margin: float = 10, gap: float = 4) -> tuple[list[str], list[Path]]:
    """Build ONE CDR for lines that share one thickness. Returns (report lines, output files)."""
    import win32com.client

    lines: list[str] = []
    tpl = find_template(order.template)
    if not tpl:
        return [f"TUDING GAGAL: template '{order.template}' tidak ada di folder DESIGN\\TUDING\\TEMPLATE"], []
    app = win32com.client.Dispatch("CorelDRAW.Application.26")
    src = app.OpenDocument(str(tpl.resolve()))
    outputs: list[Path] = []
    try:
        src.Unit = CDR_MM
        units, notes = analyse(src.Pages.Item(1))
        lines += [f"catatan template: {n}" for n in notes]
        if not units:
            return [f"TUDING GAGAL ({tpl.name}): " + "; ".join(notes)], []
        by_letter = {u.letter: u for u in units}
        # A model whose outer outline is missing (e.g. moved off the page) would not be cut correctly.
        typical = sorted(len(u.shapes) for u in units)[len(units) // 2]
        incomplete = {u.letter for u in units if len(u.shapes) < typical}
        ordered = {m for m, _ in order.lines}
        for L in sorted(incomplete & ordered):  # only relevant when that model is actually ordered
            lines.append(f"PERLU CEK TEMPLATE: model {L} kurang objek dibanding model lain "
                         f"(garis potong/outline kemungkinan tergeser di template) - cek sebelum produksi")
        lines.append(f"Template {tpl.stem}: model tersedia {', '.join(sorted(by_letter))}")

        todo, skipped, too_long = [], [], []
        for i, (letter, name) in enumerate(order.lines):
            th = order.thickness_of(i)
            if len(name.split()) > MAX_WORDS:
                too_long.append((letter, name))
            elif letter in by_letter:
                todo.append((letter, name, th))
            else:
                skipped.append((letter, name))
        for letter, name in too_long:
            lines.append(f"  PERLU CEK: '{name}' lebih dari {MAX_WORDS} kata -> tidak diproduksi "
                         f"(minta pembeli memilih maks {MAX_WORDS} kata)")
        for letter, name in skipped:
            lines.append(f"  PERLU CEK: model {letter} tidak ada di template -> '{name}' tidak diproduksi")

        uw = max(u.right - u.left for u in units)
        uh = max(u.top - u.bottom for u in units)
        label_h = 8.0     # under every stick: thickness label (INFO layer)
        block_h = 0.0     # no info block: only "<invoice tail> <thickness>" under every stick
        per_row = max(1, int((sheet_w - 2 * margin + gap) // (uw + gap)))
        rows = max(1, int((sheet_h - 2 * margin - block_h + gap) // (uh + label_h + gap)))
        per_sheet = per_row * rows

        # 2mm and 3mm cannot be cut from the same acrylic sheet: one group of pages per thickness.
        groups = {}
        for item in todo:
            groups.setdefault(item[2], []).append(item)
        order_keys = sorted(groups, key=lambda t: (t == "", t))
        chunks = [(th, groups[th][i:i + per_sheet]) for th in order_keys
                  for i in range(0, len(groups[th]), per_sheet)]

        # CorelDRAW cannot copy shapes between documents, so production pages are added to the
        # opened template, the catalogue page is deleted, and the result is saved under a NEW name.
        catalogue = src.Pages.Item(1)
        pages = []
        seq = 0
        for sheet_no, (th, chunk) in enumerate(chunks, 1):
            pg = src.AddPages(1)
            pg.SizeWidth, pg.SizeHeight = sheet_w, sheet_h
            pg.Activate()
            # Product always on the template's own printing layer (e.g. "Layer 1"), never on Guides/INFO.
            src_layer = units[0].shapes[0].Layer.Name if units[0].shapes else "Layer 1"
            layer = next((pg.Layers.Item(i) for i in range(1, pg.Layers.Count + 1)
                          if pg.Layers.Item(i).Name == src_layer), None) or pg.CreateLayer(src_layer)
            layer.Printable = True
            info = _info_layer(pg)
            layer.Activate()
            used_rows = 0
            for k, (letter, name, _th) in enumerate(chunk):
                seq += 1
                u = by_letter[letter]
                r, c = divmod(k, per_row)
                used_rows = max(used_rows, r + 1)
                x = margin + c * (uw + gap)
                y_top = sheet_h - margin - r * (uh + label_h + gap)
                # Copy back-to-front (Shapes.Item(1) is the TOP object) so stacking order is preserved:
                # each copy lands on top of the previous one, exactly as in the template.
                copied = app.CreateShapeRange()
                for sh in reversed(u.shapes):
                    copied.Add(sh.CopyToLayer(layer))
                # Each page has its own coordinate frame: measure the copy on THIS page and move it so the
                # stick outline lands at (x, y_top). Offsets inside the unit are frame independent.
                dx, dy = x - u.left, y_top - u.top
                copied.Move(x - (copied.LeftX + (u.left - u.rng_left)), y_top - (copied.TopY + (u.top - u.rng_top)))
                # Per stick, flat and centred under the tip: "<invoice tail> <thickness>", e.g. "0004 3mm".
                _info_text(info, f"{inv_tail(order_id)} {th or '?mm'}", x + (u.right - u.left) / 2,
                           y_top - (u.top - u.bottom) - 0.8, 9, center=True, black=bool(th), red=not th, height_mm=LABEL_H_MM)
                txt = None
                for i in range(1, copied.Count + 1):
                    txt = next((n for n in _walk(copied.Item(i)) if _is_nama(n)), None)
                    if txt is not None:
                        break
                if txt is None:
                    lines.append(f"  PERLU CEK: teks NAMA model {letter} tidak ketemu untuk '{name}'")
                    continue
                bx, by, bw, bh = u.label
                ratio = _fit_name(txt, name, (bx - u.left + x, by - u.top + y_top, bw, bh))
                flag = " -> PERLU CEK: nama sangat panjang, huruf jadi kecil" if ratio < MIN_FONT_RATIO else ""
                if letter in incomplete:
                    flag += " -> PERLU CEK: template model ini tidak lengkap"
                if not th:
                    flag += " -> PERLU CEK: ketebalan belum diisi"
                shrink = f" (font {ratio:.0%})" if ratio < 0.999 else ""
                lines.append(f"  {seq:03d}. model {letter} | {name} | {th or '?mm'}{shrink}{flag}")
            bottom = sheet_h - margin - used_rows * (uh + label_h + gap) + gap
            pages.append((sheet_no, pg, len(chunk), th, info, bottom))
        if not pages:
            return lines + ["TUDING: tidak ada pcs yang bisa diproduksi"], []
        catalogue.Delete()
        out_dir.mkdir(parents=True, exist_ok=True)
        total = order.pcs_total if order.pcs_total is not None else len(todo)
        thick_txt = "-".join(t for t in order_keys if t) or "TEBAL-BELUM-DIISI"
        cdr = out_dir / f"{order_id}_TUDING_{thick_txt}_{len(todo)}pcs.cdr"   # thickness + pcs in the file name
        per_thick = order.thick_summary or {t: len(groups[t]) for t in order_keys}
        tpl_code = tpl.stem.split("-")[0]
        for sheet_no, pg, n, th, info, bottom in pages:
            pg.Activate()
            # Notes block UNDER the sticks (INFO layer: visible in CorelDRAW, not printed).
            y = bottom - 6
            all_thick = ""
            if len(per_thick) > 1:
                all_thick = "   |   semua ketebalan: " + ", ".join(f"{t or '?'} x{c}" for t, c in per_thick.items())
            block = [f"INVOICE: {order_id}   |   TOTAL PESANAN: {total} PCS   |   TEMPLATE: {tpl_code}"
                     f"   |   LEMBAR {sheet_no}/{len(pages)}",
                     f"KETEBALAN LEMBAR INI: {th or 'BELUM DIISI'}  ({n} pcs di lembar ini){all_thick}"]
            block += [f"CATATAN: {nt}" for nt in order.notes] or ["CATATAN: -"]
            png = out_dir / f"{order_id}_TUDING_{thick_txt}_lembar{sheet_no}_proof.png"
            try:
                o = app.CreateStructExportOptions()
                o.ResolutionX = o.ResolutionY = 60
                o.ImageType = 4
                o.AntiAliasingType = 1
                src.Export(str(png.resolve()), 802, 0, o, app.CreateStructPaletteOptions())
            except Exception:
                pass
            lines.append(f"Lembar tuding {sheet_no}: {n} pcs, ketebalan {th or 'BELUM DIISI'} "
                         f"(halaman {sheet_no} di {cdr.name})")
        if order.notes:
            lines.append("Catatan untuk printing: " + " | ".join(order.notes))
        src.SaveAs(str(cdr.resolve()), app.CreateStructSaveAsOptions())
        outputs.append(cdr)
        counts = {}
        for letter, _n, _t in todo:
            counts[letter] = counts.get(letter, 0) + 1
        pcs_txt = f" | PCS pesanan {order.pcs_total}" if order.pcs_total is not None else ""
        lines.insert(1, "Rekap: " + ", ".join(f"model {k} x{v}" for k, v in sorted(counts.items()))
                     + f" | diproduksi {len(todo)} pcs{pcs_txt}")
    finally:
        src.Dirty = False
        src.Close()
    return lines, outputs


def _info_layer(page):
    """Non-printing 'INFO' layer for notes to the printing team."""
    try:
        layer = page.CreateLayer("INFO")
        layer.Printable = False
        return layer
    except Exception:
        return None


def inv_tail(order_id: str, n: int = 4) -> str:
    """'INV-0002' -> '0002', '2511ABC123456' -> '3456': the last n digits of the invoice."""
    import re
    digits = "".join(re.findall(r"\d", order_id))
    return digits[-n:] if digits else order_id[-n:]


def _info_text(layer, text, x, y_top, size, center=False, red=False, vertical=False, black=False,
               height_mm: float = 0.0):
    """Text on the INFO layer with its TOP at y_top (never blocks production if it fails).
    vertical=True: rotated 90 deg (reads bottom-to-top), RIGHT edge at x and BOTTOM at y_top."""
    if layer is None:
        return
    try:
        t = layer.CreateArtisticText(x, y_top, text)
        try:
            t.Text.Story.Size = size
        except Exception:
            pass
        rgb = (220, 30, 30) if red else (0, 0, 0) if black else (0, 70, 220)
        try:
            # ApplyUniformFill works even when the template's default text style has no fill
            # (RMUV10), where Fill.UniformColor.RGBAssign raises.
            t.Fill.ApplyUniformFill(t.Application.CreateRGBColor(*rgb))
        except Exception:
            pass
        if vertical:
            t.Rotate(90)
            t.Move(x - t.RightX, y_top - t.BottomY)
            return
        if height_mm and t.SizeHeight > 0:
            # Templates differ in drawing scale (RMUV10 renders 9pt much bigger than RMUV19), so the
            # label is forced to the same physical height in every template.
            f = height_mm / t.SizeHeight
            t.Stretch(f, f)
        dx = -(t.RightX - t.LeftX) / 2 if center else 0.0
        t.Move(dx, y_top - t.TopY)
    except Exception:
        pass


def _label_box(u: Unit) -> tuple[float, float, float, float]:
    """The white label behind NAMA as (center_x, center_y, width, height) in template coordinates.
    Falls back to a box around the original text (twice its length) when no label shape is found."""
    nm = u.name_text
    best = None
    for s in (x for top in u.shapes for x in _walk(top)):
        if s.Type not in (RECT, CURVE) or s is nm:
            continue
        if s.LeftX - 0.5 <= nm.LeftX and s.RightX + 0.5 >= nm.RightX and s.BottomY - 0.5 <= nm.BottomY and s.TopY + 0.5 >= nm.TopY:
            area = s.SizeWidth * s.SizeHeight
            if area < (u.right - u.left) * (u.top - u.bottom) * 0.5 and (best is None or area < best[0]):
                best = (area, s)
    if best:
        s = best[1]
        return s.CenterX, s.CenterY, s.SizeWidth, s.SizeHeight
    vertical = abs(nm.RotationAngle % 180 - 90) < 1
    w, h = nm.SizeWidth, nm.SizeHeight
    return nm.CenterX, nm.CenterY, (w * 1.4 if vertical else w * 2), (h * 2 if vertical else h * 1.4)


LABEL_RE = re.compile(r"^\S{0,8} (?:\d+(?:[.,]\d+)?mm|\?mm)$")


def combine(cdrs: list[Path], out: Path, width: float = 900, margin: float = 10, gap: float = 8) -> Path:
    """All production CDRs of a batch in ONE CorelDRAW file. Every source file becomes one block
    (its sticks + labels); blocks are packed left-to-right in rows, one row group per thickness
    (file name contains _2mm_/_3mm_). Labels stay on the non-printing INFO layer."""
    import win32com.client
    app = win32com.client.Dispatch("CorelDRAW.Application.26")
    doc = app.CreateDocument()
    try:
        doc.Unit = CDR_MM
        pg = doc.Pages.Item(1)
        layer = pg.ActiveLayer
        info = _info_layer(pg)
        layer.Activate()

        def thick(p: Path) -> str:
            m = re.search(r"_TUDING_([^_]+)_", p.stem)
            return m.group(1) if m else ""

        blocks = []
        for p in sorted(cdrs, key=lambda p: (thick(p), p.name)):
            before = layer.Shapes.Count
            layer.Import(str(p.resolve()), 0, app.CreateStructImportOptions())
            rng = app.CreateShapeRange()
            for i in range(1, layer.Shapes.Count - before + 1):
                rng.Add(layer.Shapes.Item(i))     # newest shapes are on top (Item 1..n)
            if rng.Count:
                blocks.append((thick(p), rng.Group()))
        x, y_top, row_h, cur_th = margin, -margin, 0.0, None
        for th, g in blocks:
            w, h = g.SizeWidth, g.SizeHeight
            if cur_th is not None and (th != cur_th or x + w > width - margin):
                x, y_top = margin, y_top - row_h - gap * (3 if th != cur_th else 1)
                row_h = 0.0
            cur_th = th
            g.Move(x - g.LeftX, y_top - g.TopY)
            x += w + gap
            row_h = max(row_h, h)
        # labels to the INFO layer (visible, not printed)
        for _th, g in blocks:
            for s in list(_walk(g)):
                if s.Type == TEXT and LABEL_RE.match(s.Text.Story.Text.strip()) and info is not None:
                    try:
                        s.MoveToLayer(info)
                    except Exception:
                        pass
        lo = min(g.BottomY for _t, g in blocks) if blocks else -margin
        height = -lo + 2 * margin
        pg.SizeWidth, pg.SizeHeight = width, height
        # shift everything so the content sits inside the page (page origin = bottom-left)
        sel = app.CreateShapeRange()
        for i in range(1, pg.Layers.Count + 1):
            L = pg.Layers.Item(i)
            for j in range(1, L.Shapes.Count + 1):
                sel.Add(L.Shapes.Item(j))
        if sel.Count:
            sel.Move(margin - sel.LeftX, height - margin - sel.TopY)
        out.parent.mkdir(parents=True, exist_ok=True)
        doc.SaveAs(str(out.resolve()), app.CreateStructSaveAsOptions())
    finally:
        doc.Dirty = False
        doc.Close()
    return out
