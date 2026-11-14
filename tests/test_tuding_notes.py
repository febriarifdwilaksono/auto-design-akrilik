import openpyxl

from app.design.tuding.core import norm_thickness, parse_order
from app.design.tuding.table import parse_table, write_template_xlsx


def test_norm_thickness():
    assert norm_thickness("3") == "3mm"
    assert norm_thickness("3 MM") == "3mm"
    assert norm_thickness("2,0") == "2mm"
    assert norm_thickness("") == ""


def test_excel_thickness_inherits_and_notes_collected(tmp_path):
    p = tmp_path / "o.xlsx"
    write_template_xlsx(p, ["RMUV19"], examples=False)
    wb = openpyxl.load_workbook(p)
    ws = wb.active
    for r in [["INV-1", "RMUV19", "A", "Budi", "3mm", 3, "warna lebih terang"],
              ["", "", "A", "Rizky", "", "", ""],
              ["", "", "B", "Siti", "2mm", "", "jangan dibalik"],
              ["INV-2", "RMUV19", "C", "Zahra", "", 1, ""]]:
        ws.append(r)
    wb.save(p)
    r = parse_table(p)
    o = r.orders["INV-1"]
    assert o.lines == [("A", "Budi"), ("A", "Rizky"), ("B", "Siti")]
    assert o.thick == ["3mm", "3mm", "2mm"]
    assert o.notes == ["warna lebih terang", "jangan dibalik"]
    assert o.errors == []
    assert any("KETEBALAN kosong" in e for e in r.orders["INV-2"].errors)


def test_text_format_thickness_and_notes(tmp_path):
    f = tmp_path / "INV-9.txt"
    f.write_text("template: RMUV10\nketebalan: 3\ncatatan: cek warna\nA | Budi\nB | Zahra | 2mm\n", encoding="utf-8")
    o = parse_order(f)
    assert o.lines == [("A", "Budi"), ("B", "Zahra")]
    assert o.thick == ["3mm", "2mm"]
    assert o.notes == ["cek warna"] and o.errors == []
