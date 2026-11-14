import json

import cv2
import numpy as np

from app.design.ganci.agent import decide, run_order
from app.design.ganci.config import GanciSpec
from app.design.ganci.qa import choose

FAST = GanciSpec(upscale=False)


def _img(path, bg=(255, 255, 255)):
    img = np.full((1200, 1200, 3), bg, np.uint8)  # big enough for 300 dpi without upscaling
    cv2.circle(img, (600, 600), 450, (40, 90, 200), -1)
    cv2.imwrite(str(path), img)
    return path


def _mask(r):
    m = np.zeros((200, 200), np.uint8)
    cv2.circle(m, (100, 100), r, 255, -1)
    return m


def test_consensus_picks_agreeing_mask_and_flags_disagreement():
    agree = choose({"color": _mask(80), "birefnet": _mask(81), "ai_general": _mask(79)})
    assert agree.auto_ok and agree.confidence > 0.94
    split = choose({"color": _mask(80), "birefnet": _mask(40), "ai_general": _mask(95)})
    assert not split.auto_ok and any("tidak sepakat" in f for f in split.flags)


def test_plain_background_auto_passes_without_api(tmp_path):
    d = decide(1, _img(tmp_path / "a.png"), tmp_path / "out", FAST)
    assert d.item is not None and not d.needs_human
    assert len(d.alternatives) == 1  # confident -> no extra alternatives built


def test_photo_background_always_needs_human(tmp_path):
    p = tmp_path / "photo.png"
    rng = np.random.default_rng(1)
    img = cv2.GaussianBlur(rng.integers(0, 255, (400, 400, 3), dtype=np.uint8), (0, 0), 8)
    cv2.circle(img, (200, 200), 120, (20, 20, 220), -1)
    cv2.imwrite(str(p), img)
    d = decide(1, p, tmp_path / "out", FAST)
    assert d.needs_human and len(d.alternatives) >= 2


def test_manual_choice_is_applied_and_logged(tmp_path):
    for i in range(2):
        _img(tmp_path / f"{i}.png")
    out = run_order(tmp_path, "T1", spec=FAST, use_corel=False, log_root=tmp_path)
    (out / "pilihan_manual.json").write_text(json.dumps({"1": "box"}), encoding="utf-8")
    run_order(tmp_path, "T1", spec=FAST, use_corel=False, log_root=tmp_path)
    state = json.loads((out / "qa_state.json").read_text(encoding="utf-8"))
    assert state["items"][0]["chosen"] == "box" and not state["items"][0]["needs_human"]
    assert "OK (dipilih manual)" in (out / "report.txt").read_text(encoding="utf-8")
    assert (tmp_path / "_log_qa.csv").read_text(encoding="utf-8").count("\n") == 5  # header + 2 runs x 2 items


def test_parse_size_from_names():
    from app.design.ganci.agent import parse_size
    assert parse_size("SHP-123_5x5") == (5.0, 5.0)
    assert parse_size("foto_3x8") == (3.0, 8.0)
    assert parse_size("4,5 x 6") == (4.5, 6.0)
    assert parse_size("order tanpa ukuran") is None
    assert parse_size("IMG_1080x1920") is None  # pixel sizes are not cm


def test_order_and_file_size_override(tmp_path):
    folder = tmp_path / "ORD_3x3"
    folder.mkdir()
    _img(folder / "a.png")
    _img(folder / "b_6x6.png")
    out = run_order(folder, spec=FAST, use_corel=False)
    st = json.loads((out / "qa_state.json").read_text(encoding="utf-8"))
    sizes = {i["image"]: i["size"] for i in st["items"]}
    assert sizes == {"a.png": "3x3", "b_6x6.png": "6x6"}
    w, h = (float(v) for v in st["items"][0]["result_cm"].split("x"))
    assert w * h <= 9.6  # displayed sizes are rounded to 0.1 cm


def test_manual_crop_removes_bottom(tmp_path):
    from app.design.ganci.enhance import apply_crop
    m = np.full((100, 100), 255, np.uint8)
    c = apply_crop(m, [0, 0.2, 0, 0])
    assert c[:80].min() == 255 and c[80:].max() == 0


def test_illustration_vs_photo_detection():
    from app.design.ganci.enhance import is_illustration
    flat = np.full((300, 300, 3), 240, np.uint8)
    cv2.circle(flat, (150, 150), 100, (40, 40, 200), -1)
    noisy = np.random.default_rng(0).integers(0, 255, (300, 300, 3), dtype=np.uint8)
    assert is_illustration(flat) and not is_illustration(noisy)


def test_size_subfolders_in_one_order(tmp_path):
    folder = tmp_path / "ORD_5x5"
    (folder / "3x3").mkdir(parents=True)
    (folder / "6x6").mkdir()
    _img(folder / "default.png")
    _img(folder / "3x3" / "kecil.png")
    _img(folder / "6x6" / "besar.png")
    out = run_order(folder, spec=FAST, use_corel=False)
    st = json.loads((out / "qa_state.json").read_text(encoding="utf-8"))
    sizes = {i["image"]: i["size"] for i in st["items"]}
    assert sizes == {"default.png": "5x5", "3x3/kecil.png": "3x3", "6x6/besar.png": "6x6"}
