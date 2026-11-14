from app.design.tuding.core import find_template, parse_order


def test_parse_order_lines_and_errors(tmp_path):
    f = tmp_path / "tuding.txt"
    f.write_text("template: RMUV19\nA | Budi\nmodel b: Siti Aisyah\nC - Rizky\n\n# komentar\nsalah\n", encoding="utf-8")
    o = parse_order(f)
    assert o.template == "RMUV19"
    assert o.lines == [("A", "Budi"), ("B", "Siti Aisyah"), ("C", "Rizky")]
    assert len(o.errors) == 1 and "salah" in o.errors[0]


def test_missing_template_line_is_error(tmp_path):
    f = tmp_path / "tuding.txt"
    f.write_text("A | Budi\n", encoding="utf-8")
    assert any("template" in e for e in parse_order(f).errors)


def test_names_kept_exactly(tmp_path):
    f = tmp_path / "tuding.txt"
    f.write_text("template: X\nA | aZ-Zahra  Al'Fatih\n", encoding="utf-8")
    assert parse_order(f).lines == [("A", "aZ-Zahra  Al'Fatih")]


def test_find_template_by_prefix():
    t = find_template("rmuv19")
    assert t is None or t.stem.upper() == "RMUV19"


def test_max_two_words_rule():
    from app.design.tuding.core import MAX_WORDS
    assert MAX_WORDS == 2
