from app.design.tuding_text import TEMPLATE_TEXT, is_block_text, parse_block_text


def test_template_text_parses_cleanly(tmp_path):
    f = tmp_path / "order.txt"
    f.write_text(TEMPLATE_TEXT, encoding="utf-8")
    assert is_block_text(f)
    r = parse_block_text(f)
    assert set(r.orders) == {"INV-001", "INV-002"} and r.errors == []
    a = r.orders["INV-001"]
    assert a.template == "RMUV19" and a.pcs_total == 3 and a.errors == []
    assert a.lines == [("A", "Budi"), ("A", "Rizky"), ("B", "Siti Aisyah")]
    assert a.thick == ["3mm", "3mm", "2mm"] and a.notes == []
    b = r.orders["INV-002"]
    assert b.lines == [("C", "Zahra")] and b.notes == ["warna dibuat lebih terang"]


def test_loose_separators_and_header_variants(tmp_path):
    f = tmp_path / "o.txt"
    f.write_text("No Invoice: 123\ntemplate = RMUV10\ntebal: 2\njumlah: 3\nnote: cek warna\n"
                 "A Budi\nmodel b - Zahra\nC. Rizky Putra\n", encoding="utf-8")
    o = parse_block_text(f).orders["123"]
    assert o.lines == [("A", "Budi"), ("B", "Zahra"), ("C", "Rizky Putra")]
    assert o.thick == ["2mm"] * 3 and o.pcs_total == 3 and o.notes == ["cek warna"] and o.errors == []


def test_problems_are_flagged(tmp_path):
    f = tmp_path / "o.txt"
    f.write_text("A | Budi\nINVOICE: X1\nPCS: 2\nA | Ahmad Fauzi Ramadhan\nB | Zahra\n", encoding="utf-8")
    r = parse_block_text(f)
    assert any("sebelum INVOICE" in e for e in r.errors)
    o = r.orders["X1"]
    assert o.lines == [("B", "Zahra")]
    assert any("lebih dari 2 kata" in e for e in o.errors)
    assert any("TEMPLATE belum diisi" in e for e in o.errors)
    assert any("KETEBALAN kosong" in e for e in o.errors)


def test_old_single_order_format_is_not_block(tmp_path):
    f = tmp_path / "INV-8.txt"
    f.write_text("template: RMUV19\nA | Budi\n", encoding="utf-8")
    assert not is_block_text(f)
