"""Image enhancement before layout: HD upscale + detail, then AI background removal.

- Upscale: Real-ESRGAN x4 on the GPU (DirectML) for small or blurry pictures, restored up to
  4K (HD_LONG_PX) and later downsampled to 300 dpi, which hides AI artefacts. Falls back to
  OpenCV dnn_superres (EDSR/FSRCNN) when Real-ESRGAN is unavailable.
- Detail: light denoise + unsharp mask (non-AI path only).
- Background: rembg models (BiRefNet in float16 on the GPU), mask computed at ~1280 px and
  refined at full resolution with a guided filter so the edge follows the real outline.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

MODELS = Path(__file__).resolve().parents[3] / "models"


@lru_cache(maxsize=3)
def _sr(model: str):
    sr = cv2.dnn_superres.DnnSuperResImpl_create()
    name, scale = model.split("_x")
    sr.readModel(str(MODELS / f"{model}.pb"))
    sr.setModel(name.lower(), int(scale))
    return sr


HD_MODE = "kualitas"  # "kualitas" = EDSR (lambat, tajam) | "cepat" = FSRCNN (instan)
HD_LONG_PX = 3840     # small/blurry pictures are restored up to 4K (long side), then printed at 300 dpi
HD_MAX_PX = 4096      # never keep more than this (memory)


def is_illustration(bgr: np.ndarray) -> bool:
    """Drawings/anime have large flat colour areas; photos have texture/noise everywhere."""
    g = cv2.cvtColor(cv2.resize(bgr, (256, 256), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    local_var = cv2.blur(g * g, (5, 5)) - cv2.blur(g, (5, 5)) ** 2
    return float((local_var < 6).mean()) > 0.35


def _resr(img: np.ndarray, warnings: list[str], label: str) -> np.ndarray | None:
    """Real-ESRGAN 4x (anime model for drawings, photo model for photos). None if unavailable."""
    from . import realesrgan
    kind = "anime" if is_illustration(img) else "photo"
    if HD_MODE == "cepat" or not realesrgan.available(kind):
        return None
    try:
        out = realesrgan.upscale4(img, kind)
        warnings.append(f"{label} -> Real-ESRGAN {kind} x4")
        return out
    except Exception as e:
        warnings.append(f"Real-ESRGAN gagal ({e}), pakai EDSR")
        return None


def upscale_if_needed(img: np.ndarray, target_long_px: int, warnings: list[str]) -> np.ndarray:
    h, w = img.shape[:2]
    if max(h, w) >= target_long_px:
        return img
    out = _resr(img, warnings, f"gambar kecil ({w}x{h}px)")
    if out is not None:
        if max(out.shape[:2]) < HD_LONG_PX:
            # second pass only as big as needed for 4K (x4 of 960 px), not x4 of the whole first result
            f = HD_LONG_PX / 4 / max(out.shape[:2])
            if f < 1:
                out = cv2.resize(out, (round(out.shape[1] * f), round(out.shape[0] * f)), interpolation=cv2.INTER_AREA)
            more = _resr(out, warnings, "lanjut ke 4K")
            out = out if more is None else more
        return _cap(out)
    if out is None:
        need = target_long_px / max(h, w)
        model = "FSRCNN_x4" if HD_MODE == "cepat" or max(h, w) > 1400 else ("EDSR_x2" if need <= 2 else "EDSR_x4")
        try:
            out = _sr(model).upsample(img)
            warnings.append(f"gambar kecil ({w}x{h}px) di-HD-kan ({model})")
        except Exception as e:
            warnings.append(f"HD gagal ({e}); pakai resize biasa")
            out = cv2.resize(img, None, fx=need, fy=need, interpolation=cv2.INTER_CUBIC)
    return out


def add_detail(img: np.ndarray) -> np.ndarray:
    den = cv2.fastNlMeansDenoisingColored(img, None, 3, 3, 7, 21)
    blur = cv2.GaussianBlur(den, (0, 0), 1.2)
    return cv2.addWeighted(den, 1.5, blur, -0.5, 0)


def blur_score(img: np.ndarray) -> float:
    """Sharpness measured at a fixed size so big and small pictures compare fairly."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    f = 800 / max(h, w)
    g = cv2.resize(g, (max(1, int(w * f)), max(1, int(h * f))), interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def is_blurry(img: np.ndarray) -> bool:
    return blur_score(img) < 120


def enhance_max(bgr: np.ndarray, target_long_px: int, warnings: list[str]) -> np.ndarray:
    """Maximum restoration for blurry / low-quality pictures (local, no API).

    1. Shrink to the picture's *real* detail level (where the blur disappears), so the
       restoration model sees crisp edges instead of soft gradients.
    2. Real-ESRGAN x4 (anime or photo model) rebuilds edges and removes JPEG artefacts;
       repeated if still below print resolution. Falls back to EDSR when unavailable.
    """
    before = blur_score(bgr)
    h, w = bgr.shape[:2]
    side = max(h, w)
    for cand in (1024, 800, 640, 520, 420, 320):
        if cand >= side:
            continue
        f = cand / side
        if blur_score(cv2.resize(bgr, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)) >= 100:
            side = cand
            break
    else:
        side = min(side, 320)
    f = side / max(h, w)
    work = cv2.resize(bgr, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else bgr
    goal = max(target_long_px, HD_LONG_PX)
    for _ in range(2):
        up = _resr(work, warnings, "gambar blur")
        if up is None:
            try:
                up = _sr("EDSR_x4").upsample(work)
                warnings.append("gambar blur -> EDSR x4 (Real-ESRGAN tidak tersedia)")
            except Exception:
                up = cv2.resize(work, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        work = up
        if max(work.shape[:2]) >= goal:
            break
    work = _cap(work)
    warnings.append(f"enhance maksimal: ketajaman {before:.0f} -> {blur_score(work):.0f} ({max(work.shape[:2])}px)")
    return work


def _cap(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    f = HD_MAX_PX / max(h, w)
    return cv2.resize(img, (round(w * f), round(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else img

def _rembg_session():
    from rembg import new_session
    return new_session("isnet-general-use")


def remove_background(rgba: np.ndarray) -> np.ndarray:
    """Return RGBA with background alpha = 0. Keeps existing transparency."""
    from rembg import remove
    pil = Image.fromarray(rgba)
    out = remove(pil, session=_rembg_session(), post_process_mask=True)
    return np.array(out.convert("RGBA"))


def plain_background_mask(rgb: np.ndarray, tol: float = 28.0) -> np.ndarray | None:
    """If the border is a near-uniform colour (white, red, black, cream...), flood-fill it.

    Returns a foreground mask, or None when the background is not plain (e.g. a photo).
    """
    h, w = rgb.shape[:2]
    # Busts/figures often touch one edge (usually the bottom), so judge each edge separately:
    # plain if at least 2 edges are >= 90% one shared colour.
    edges = [rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]
    corners = np.array([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]], np.float32)
    ref = np.median(np.concatenate([e[: max(3, len(e) // 10)] for e in edges]).astype(np.float32), axis=0)
    uniform = [np.mean(np.linalg.norm(e.astype(np.float32) - ref, axis=1) < tol) >= 0.9 for e in edges]
    if sum(uniform) < 2 or np.min(np.linalg.norm(corners - ref, axis=1)) > tol:
        return None
    dist = np.linalg.norm(rgb.astype(np.float32) - ref, axis=2)
    bgcand = (dist < tol).astype(np.uint8)
    flood = bgcand.copy()
    ff = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(0, w, max(1, w // 50)):
        for y in (0, h - 1):
            if flood[y, x] == 1:
                cv2.floodFill(flood, ff, (x, y), 2)
    for y in range(0, h, max(1, h // 50)):
        for x in (0, w - 1):
            if flood[y, x] == 1:
                cv2.floodFill(flood, ff, (x, y), 2)
    return (flood != 2).astype(np.uint8) * 255


def fill_holes(mask: np.ndarray, keep_frac: float | None = None) -> np.ndarray:
    """Fill holes inside the object.

    keep_frac=None: fill every hole (colour-key masks).
    keep_frac=f: only fill holes smaller than f x object area. Bigger enclosed regions are real
    background (e.g. wall visible between a braid and the neck) and stay transparent, i.e. clear
    acrylic, instead of being printed. The laser still follows the outer edge only.
    """
    m = (mask > 127).astype(np.uint8) * 255
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    solid = np.zeros_like(m)
    cv2.drawContours(solid, contours, -1, 255, -1)
    if keep_frac is None:
        return solid
    holes = cv2.subtract(solid, m)
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(holes)
    limit = keep_frac * max(1, int((m > 0).sum()))
    out = m.copy()
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < limit:
            out[lbl == i] = 255
    return out


STRATEGIES = ("color", "human", "birefnet", "birefnet_lite", "ai_anime", "ai_general", "birefnet_portrait", "box")
MODEL_OF = {"ai_general": "isnet-general-use", "ai_anime": "isnet-anime",
            "birefnet": "birefnet-general", "birefnet_lite": "birefnet-general-lite",
            "birefnet_portrait": "birefnet-portrait", "human_seg": "u2net_human_seg"}
GPU_OK = {"isnet-general-use", "isnet-anime", "u2net_human_seg"}
# BiRefNet float32 does not fit integrated-GPU memory. Its float16 copy fits (AMD 880M: ~3 s vs ~9 s CPU),
# but one fused kernel can exceed the Windows 2 s GPU timeout (TDR); the GPU is then lost for the whole
# process and Real-ESRGAN drops to the CPU too. So BiRefNet stays on the CPU unless a model is listed here.
GPU_FP16: set[str] = set()
_PREP_CACHE: dict = {}
_MASK_CACHE: dict = {}


def _fp16_class(model: str):
    """rembg session class whose model file is a float16 copy (converted once, cached next to it)."""
    import os
    from rembg.sessions import sessions_class
    base = next(c for c in sessions_class if c.name() == model)

    @classmethod
    def download_models(cls, *args, **kwargs):
        src = base.download_models(*args, **kwargs)
        dst = os.path.join(os.path.dirname(src), f"{model}-fp16.onnx")
        if not os.path.exists(dst):
            import onnx
            from onnxconverter_common import float16
            onnx.save(float16.convert_float_to_float16(onnx.load(src), keep_io_types=True), dst + ".tmp")
            os.replace(dst + ".tmp", dst)
        return dst

    return type(base.__name__ + "FP16", (base,), {"download_models": download_models})


@lru_cache(maxsize=4)
def _gpu_fp16_session(model: str):
    import onnxruntime as ort
    if "DmlExecutionProvider" not in ort.get_available_providers():
        return None
    try:
        return _fp16_class(model)(model, ort.SessionOptions(), providers=["DmlExecutionProvider"])
    except Exception:
        return None


def _run_mask(model: str, small: np.ndarray) -> np.ndarray:
    """Mask from a rembg model: GPU float16 first for BiRefNet, CPU if the GPU fails (out of memory)."""
    from rembg import remove

    def go(sess):
        return np.array(remove(Image.fromarray(small), session=sess, only_mask=True, post_process_mask=True))
    if model in GPU_FP16:
        sess = _gpu_fp16_session(model)
        if sess is not None:
            try:
                return go(sess)
            except Exception:
                _gpu_fp16_session.cache_clear()
                GPU_FP16.discard(model)  # stay on CPU for this model until restart
    return go(_session(model))


def refine_edge(mask: np.ndarray, rgb: np.ndarray) -> np.ndarray:
    """Snap a mask upscaled from ~1280 px onto the real outline of the full-size picture.

    Guided filter: the mask edge follows colour edges of the image, so no background halo stays
    outside the object and no object part is shaved off. Output is 0/255 (cut line)."""
    h, w = rgb.shape[:2]
    soft = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR) if mask.shape[:2] != (h, w) else mask
    r = max(2, int(max(h, w) / 600))
    try:
        g = cv2.ximgproc.guidedFilter(np.ascontiguousarray(rgb), soft, r, (0.02 * 255) ** 2)
    except Exception:
        g = soft
    return (g > 127).astype(np.uint8) * 255


@lru_cache(maxsize=4)  # each BiRefNet session needs several GB while running
def _session(model: str):
    from rembg import new_session
    import onnxruntime as ort
    providers = ["CPUExecutionProvider"]
    if model in GPU_OK and "DmlExecutionProvider" in ort.get_available_providers():
        providers = ["DmlExecutionProvider", "CPUExecutionProvider"]
    def cpu_opts():
        # Without the arena, memory is returned after each image (BiRefNet: ~7.4 GB held -> ~1.2 GB).
        so = ort.SessionOptions()
        so.enable_cpu_mem_arena = False
        so.enable_mem_pattern = False
        return so
    try:
        if providers[0] == "CPUExecutionProvider":
            return new_session(model, providers=providers, sess_opts=cpu_opts())
        return new_session(model, providers=providers)
    except Exception:
        return new_session(model, providers=["CPUExecutionProvider"], sess_opts=cpu_opts())


def prepare(src: Path, target_long_px: int, upscale: bool = True) -> tuple[np.ndarray, bool, list[str]]:
    """Load + HD upscale + detail once per file. Returns (rgba, had_alpha, warnings)."""
    key = (str(src), target_long_px, upscale)
    if key in _PREP_CACHE:
        rgba, had_alpha, w = _PREP_CACHE[key]
        return rgba.copy(), had_alpha, list(w)
    warnings: list[str] = []
    pil = Image.open(src)
    pil.load()
    rgba = np.array(pil.convert("RGBA"))
    had_alpha = pil.mode in ("RGBA", "LA") and rgba[..., 3].min() < 250
    bgr = cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2BGR)
    alpha = rgba[..., 3]
    blurry = is_blurry(bgr)
    if upscale and blurry:
        bgr = enhance_max(bgr, target_long_px, warnings)
    elif upscale:
        n = len(warnings)
        bgr = upscale_if_needed(bgr, target_long_px, warnings)
        if not any("Real-ESRGAN" in w for w in warnings[n:]):  # Real-ESRGAN output is already clean
            bgr = add_detail(bgr)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    if alpha.shape != rgb.shape[:2]:
        alpha = cv2.resize(alpha, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
    out = np.dstack([rgb, alpha])
    _PREP_CACHE[key] = (out, had_alpha, warnings)
    return out.copy(), had_alpha, list(warnings)


def make_mask(rgba: np.ndarray, strategy: str, _parts: dict | None = None) -> np.ndarray | None:
    """Foreground mask (uint8 0/255) for a strategy, or None if it does not apply."""
    rgb = np.ascontiguousarray(rgba[..., :3])
    if strategy == "color":
        m = plain_background_mask(rgb, )
        return None if m is None else fill_holes(m)
    if strategy in MODEL_OF:
        # Models work at ~1024 px internally: run on a small copy, refine the mask at full size.
        h, w = rgb.shape[:2]
        f = min(1.0, 1280 / max(h, w))
        small = cv2.resize(rgb, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else rgb
        a = _run_mask(MODEL_OF[strategy], small)
        if a.ndim == 3:
            a = a[..., 0]
        a = fill_holes((a > 127).astype(np.uint8) * 255, keep_frac=0.002)
        if f < 1:
            a = fill_holes(refine_edge(a, rgb), keep_frac=0.002)
        return a
    if strategy == "human":
        # Person photos: BiRefNet-portrait detail, limited to where the human-only model sees a person.
        # Drops tables, bowls, background people/objects that the general models keep.
        detail = _parts.get("birefnet_portrait") if _parts else make_mask(rgba, "birefnet_portrait")
        person = _parts.get("human_seg") if _parts else make_mask(rgba, "human_seg")
        if detail is None or person is None or (person > 127).mean() < 0.02:
            return None
        k = max(15, int(max(person.shape) * 0.06)) | 1  # generous: never cut sleeves/hair the person-model misses
        near = cv2.dilate(person, np.ones((k, k), np.uint8))
        m = ((detail > 127) & (near > 127)).astype(np.uint8) * 255
        n, lbl, stats, _ = cv2.connectedComponentsWithStats(m)
        if n > 2:  # keep the main body only
            biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            m = np.where(lbl == biggest, 255, 0).astype(np.uint8)
        return fill_holes(m, keep_frac=0.002)
    if strategy == "box":  # keep the whole picture as a rounded rectangle
        h, w = rgb.shape[:2]
        m = np.zeros((h, w), np.uint8)
        r = max(4, min(h, w) // 12)
        cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1)
        cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
        for cx, cy in [(r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)]:
            cv2.circle(m, (cx, cy), r, 255, -1)
        return m
    raise ValueError(f"unknown strategy {strategy}")


def cached_mask(src: Path, rgba: np.ndarray, strategy: str) -> np.ndarray | None:
    key = (str(src), rgba.shape, strategy)
    if key not in _MASK_CACHE:
        parts = None
        if strategy == "human":  # reuse the portrait/person masks instead of recomputing them
            parts = {k: cached_mask(src, rgba, k) for k in ("birefnet_portrait", "human_seg")}
        _MASK_CACHE[key] = make_mask(rgba, strategy, parts)
    m = _MASK_CACHE[key]
    return None if m is None else m.copy()


def is_plain(rgba: np.ndarray) -> bool:
    return plain_background_mask(np.ascontiguousarray(rgba[..., :3])) is not None


def default_order(rgba: np.ndarray, had_alpha: bool) -> list[str]:
    """Candidate strategies (all are computed; QA picks the consensus)."""
    if had_alpha:
        return ["alpha"]
    if is_plain(rgba):
        return ["color", "birefnet_lite", "ai_anime", "ai_general"]
    return ["human", "birefnet_portrait", "ai_general", "ai_anime"]  # max 2 BiRefNet variants in RAM


def apply_crop(mask: np.ndarray, crop: list[float] | None) -> np.ndarray:
    """crop = [top, bottom, left, right] as fractions (0-0.9) of the picture to cut away."""
    if not crop or not any(crop):
        return mask
    h, w = mask.shape[:2]
    t, b, l, r = [min(0.9, max(0.0, float(x))) for x in crop]
    out = np.zeros_like(mask)
    y0, y1, x0, x1 = int(h * t), int(h * (1 - b)), int(w * l), int(w * (1 - r))
    if y1 > y0 and x1 > x0:
        out[y0:y1, x0:x1] = mask[y0:y1, x0:x1]
    return out


def enhance(src: Path, target_long_px: int, warnings: list[str], remove_bg: bool = True,
            upscale: bool = True, strategy: str = "auto", crop: list[float] | None = None) -> np.ndarray:
    """Prepared RGBA with alpha set by the chosen strategy ("auto" = first of default_order)."""
    rgba, had_alpha, w = prepare(src, target_long_px, upscale)
    warnings.extend(w)
    if not remove_bg:
        return rgba
    if strategy == "auto":
        strategy = default_order(rgba, had_alpha)[0]
    if strategy == "alpha":
        rgba[..., 3] = apply_crop(rgba[..., 3], crop)
        return rgba
    m = cached_mask(src, rgba, strategy)
    if m is None:
        raise ValueError(f"strategi {strategy} tidak cocok untuk gambar ini")

    if strategy == "box":
        warnings.append("background TIDAK dihapus (bentuk kotak membulat)")
    rgba[..., 3] = apply_crop(m, crop)
    if crop and any(crop):
        warnings.append("dipotong manual oleh desainer")
    return rgba
