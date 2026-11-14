import cv2
import numpy as np

from app.design.ganci.agent import run_order
from app.design.ganci.batch import MARKER, combine
from app.design.ganci.config import GanciSpec, SheetSpec
from app.design.ganci.layout import pack, rotated

FAST = GanciSpec(upscale=False)


def _img(path, w=1200, h=1200):
    img = np.full((h, w, 3), 255, np.uint8)
    cv2.ellipse(img, (w // 2, h // 2), (w // 4, h * 2 // 5), 0, 0, 360, (40, 90, 200), -1)
    cv2.imwrite(str(path), img)
    return path


def _order(root, name, n):
    f = root / name
    f.mkdir(parents=True)
    for i in range(n):
        _img(f / f"{i}.png")
    run_order(f, name, spec=FAST, use_corel=False)
    return f


def test_rotated_item_stays_inside_its_box(tmp_path):
    f = _order(tmp_path, "R", 1)
    from app.design.ganci.agent import item_from_dict
    import json
    d = json.loads((f / "_output" / "items.json").read_text(encoding="utf-8"))
    it = item_from_dict(d["items"][0], f / "_output")
    r = rotated(it)
    assert (round(r.box_w_mm, 3), round(r.box_h_mm, 3)) == (round(it.box_h_mm, 3), round(it.box_w_mm, 3))
    xs = [x for x, _ in r.cut[0]]
    ys = [y for _, y in r.cut[0]]
    assert min(xs) > -0.01 and max(xs) < r.box_w_mm + 0.01 and min(ys) > -0.01 and max(ys) < r.box_h_mm + 0.01
    assert r.art_png.exists()


def test_combine_puts_many_orders_on_fewer_sheets(tmp_path):
    for k in range(4):
        _order(tmp_path, f"ORD{k}_5x5", 3)
    sheet = SheetSpec()
    target = combine(tmp_path, sheet, use_corel=False)
    report = (target / "daftar_gabungan.txt").read_text(encoding="utf-8")
    assert "Total: 12 ganci dari 4 order." in report
    assert "Lembar akrilik: 1 (kalau per order terpisah: 4)" in report
    assert len(list(target.glob("GABUNGAN_lembar*_potong.svg"))) == 1
    assert all((tmp_path / f"ORD{k}_5x5" / "_output" / MARKER).exists() for k in range(4))
    assert combine(tmp_path, sheet, use_corel=False) is None  # nothing new to combine


def test_flagged_items_are_still_produced_and_reported(tmp_path):
    f = tmp_path / "FOTO"
    f.mkdir()
    rng = np.random.default_rng(1)
    img = cv2.GaussianBlur(rng.integers(0, 255, (400, 400, 3), dtype=np.uint8), (0, 0), 8)
    cv2.circle(img, (200, 200), 120, (20, 20, 220), -1)
    cv2.imwrite(str(f / "p.png"), img)
    out = run_order(f, "FOTO", spec=FAST, use_corel=False)  # photo background -> waits for check
    import json
    assert json.loads((out / "items.json").read_text(encoding="utf-8"))["pending"] == 1
    data = json.loads((out / "items.json").read_text(encoding="utf-8"))
    assert len(data["items"]) == 1 and data["items"][0]["label"].endswith("CEK")  # in the CDR, marked
    assert (f / "PERLU_CEK.txt").exists()                                          # design team notified
    assert combine(tmp_path, SheetSpec(), use_corel=False) is not None


def test_pack_keeps_order_groups_together(tmp_path):
    a = _order(tmp_path, "A", 2)
    b = _order(tmp_path, "B", 2)
    from app.design.ganci.agent import item_from_dict
    import json
    items = []
    for f in (a, b):
        d = json.loads((f / "_output" / "items.json").read_text(encoding="utf-8"))
        items += [item_from_dict(x, f / "_output") for x in d["items"]]
    sheets = pack(items, SheetSpec(), group=lambda it: it.label.rsplit("-", 1)[0])
    labels = [p.item.label.rsplit("-", 1)[0] for p in sheets[0]]
    assert labels == sorted(labels, key=lambda s: labels.index(s))  # contiguous groups
    assert labels[:2] == ["A", "A"] and labels[2:] == ["B", "B"]
