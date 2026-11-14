import openpyxl

from app.design.tuding.table import is_table_file, parse_table, write_template_xlsx


def _xlsx(tmp_path, rows):
    p = tmp_path / "o.xlsx"
    write_template_xlsx(p, ["RMUV19", "RMUV10"])
    wb = openpyxl.load_workbook(p)
    ws = wb.active
    ws.delete_rows(2, 10)
    for r in rows:  # rows are [invoice, template, model, nama, pcs]; thickness 3mm is filled in
        ws.append(r[:4] + ["3mm" if r[3] else "", r[4]])
    wb.save(p)
    return p


def test_excel_one_row_one_piece_and_pcs_is_only_a_marker(tmp_path):
    p = _xlsx(tmp_path, [["INV-1", "RMUV19", "A", "Budi", 3], ["", "", "a", "Rizky", ""], ["", "", "B", "Siti Aisyah", ""],
                         ["INV-2", "RMUV10", "C", "Zahra", 1]])
    r = parse_table(p)
    assert set(r.orders) == {"INV-1", "INV-2"}
    o = r.orders["INV-1"]
    assert o.template == "RMUV19" and o.pcs_total == 3 and o.errors == []
    assert o.lines == [("A", "Budi"), ("A", "Rizky"), ("B", "Siti Aisyah")]   # not multiplied
    assert r.orders["INV-2"].lines == [("C", "Zahra")] and r.orders["INV-2"].pcs_total == 1


def test_pcs_mismatch_and_bad_rows_are_flagged(tmp_path):
    p = _xlsx(tmp_path, [["INV-1", "RMUV19", "A", "Budi", 5], ["", "", "A", "Rizky", ""],
                         ["INV-2", "RMUV19", "A", "Ahmad Fauzi Ramadhan", 2], ["", "", "?", "Budi", ""],
                         ["INV-3", "", "A", "Zahra", ""], ["INV-4", "RMUV19", "A", "Umar", "dua"]])
    r = parse_table(p)
    assert any("tidak sama dengan PCS pesanan (5)" in e for e in r.orders["INV-1"].errors)
    assert r.orders["INV-2"].lines == [] and len(r.orders["INV-2"].errors) == 2
    assert any("TEMPLATE kosong" in e for e in r.orders["INV-3"].errors)
    assert any("PCS (total pesanan) belum diisi" in e for e in r.orders["INV-3"].errors)
    assert any("bukan angka" in e for e in r.orders["INV-4"].errors)


def test_text_table_with_header_and_separators(tmp_path):
    p = tmp_path / "order.txt"
    p.write_text("invoice | model | nama | pcs | template | ketebalan\nINV-7 | A | Budi | 2 | RMUV19 | 3mm\nINV-7 | B | Zahra |  |  |\n",
                 encoding="utf-8")
    assert is_table_file(p)
    r = parse_table(p)
    assert r.orders["INV-7"].lines == [("A", "Budi"), ("B", "Zahra")] and r.orders["INV-7"].errors == []


def test_old_format_is_not_a_table(tmp_path):
    p = tmp_path / "INV-8.txt"
    p.write_text("template: RMUV19\nA | Budi\n", encoding="utf-8")
    assert not is_table_file(p)
