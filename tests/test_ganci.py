import cv2
import numpy as np

from app.design.ganci.config import GanciSpec, SheetSpec
from app.design.ganci.item import process_image

FAST = GanciSpec(upscale=False)
from app.design.ganci.layout import pack, write_sheet


def _img(path, kind="circle", bg=255):
    img = np.full((500, 500, 3), bg, np.uint8)
    if kind == "circle":
        cv2.circle(img, (250, 250), 180, (30, 120, 220), -1)
    else:
        cv2.rectangle(img, (50, 150), (450, 350), (30, 180, 90), -1)
    cv2.imwrite(str(path), img)
    return path


def test_fits_size_and_has_hole(tmp_path):
    it = process_image(1, _img(tmp_path / "a.png"), tmp_path / "out", FAST)
    assert it.box_w_mm * it.box_h_mm <= 2500 * 1.01
    assert not it.warnings
    hx, hy = it.hole_center
    assert 0 < hx < it.box_w_mm and 0 < hy < it.art_y_mm  # hole above the artwork


def test_busy_background_is_flagged(tmp_path):
    p = tmp_path / "b.png"
    img = np.random.default_rng(0).integers(0, 255, (400, 400, 3), dtype=np.uint8)
    cv2.imwrite(str(p), img)
    # Pure noise has no object: the agent must either flag it or refuse, never pass it silently.
    try:
        it = process_image(1, p, tmp_path / "out", FAST)
        assert any("AI" in w for w in it.warnings)
    except ValueError:
        pass


def test_low_resolution_flagged(tmp_path):
    p = tmp_path / "c.png"
    img = np.full((60, 60, 3), 255, np.uint8)
    cv2.circle(img, (30, 30), 25, (0, 0, 200), -1)
    cv2.imwrite(str(p), img)
    it = process_image(1, p, tmp_path / "out", FAST)
    assert any("dpi" in w for w in it.warnings)


def test_pack_and_svgs_stay_on_sheet(tmp_path):
    sheet = SheetSpec()
    items = [process_image(i, _img(tmp_path / f"{i}.png", "rect" if i % 2 else "circle"), tmp_path / "o", FAST)
             for i in range(1, 21)]
    sheets = pack(items, sheet)
    assert sum(len(s) for s in sheets) == 20
    for s in sheets:
        for p in s:
            assert p.x + p.item.box_w_mm <= sheet.width_mm - sheet.margin_mm
            assert p.y + p.item.box_h_mm <= sheet.height_mm - sheet.margin_mm
    files = write_sheet(sheets[0], sheet, tmp_path / "svg", "T", "ORD")
    assert "<polygon" in files["potong"].read_text() and "<image" in files["cetak"].read_text()
