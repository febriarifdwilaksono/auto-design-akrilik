"""Local, free quality check for background removal (no API).

Several independent cut-out methods are run on the same picture. Where they agree, the
result is very likely right; where they disagree, a human must look. The agent only
auto-passes a cut-out when agreement is high AND basic sanity checks pass.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

# Preference when scores tie: best general model first.
PREFERENCE = ["color", "human", "birefnet", "birefnet_lite", "birefnet_portrait", "ai_anime", "ai_general", "alpha", "box"]
AUTO_PASS_IOU = 0.94      # consensus needed to skip manual check
MIN_VOTERS = 2            # need at least this many other methods agreeing


@dataclass
class QaResult:
    chosen: str
    confidence: float                     # mean IoU of chosen mask vs the others (0-1)
    scores: dict[str, float]
    flags: list[str] = field(default_factory=list)

    @property
    def auto_ok(self) -> bool:
        return not self.flags


def _small(m: np.ndarray, side: int = 384) -> np.ndarray:
    h, w = m.shape[:2]
    f = side / max(h, w)
    return cv2.resize(m, (max(1, int(w * f)), max(1, int(h * f))), interpolation=cv2.INTER_NEAREST) > 127


def iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 1.0


def sanity_flags(mask: np.ndarray) -> list[str]:
    flags = []
    m = mask > 127
    cover = m.mean()
    if cover < 0.04:
        flags.append("objek sangat kecil/terhapus hampir semua")
    if cover > 0.97:
        flags.append("background kemungkinan tidak terhapus")
    n, _, stats, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n > 2:
        areas = sorted(stats[1:, cv2.CC_STAT_AREA], reverse=True)
        if areas[1] > 0.08 * areas[0]:
            flags.append(f"objek terpecah jadi {n - 1} bagian")
    return flags


def choose(masks: dict[str, np.ndarray]) -> QaResult:
    """Pick the consensus mask among candidates."""
    valid = {k: _small(v) for k, v in masks.items() if v is not None}
    if not valid:
        return QaResult("box", 0.0, {}, ["semua metode gagal"])
    if len(valid) == 1:
        k = next(iter(valid))
        return QaResult(k, 0.0, {k: 0.0}, ["hanya 1 metode berhasil, tidak bisa dibandingkan"] + sanity_flags(masks[k]))

    scores = {}
    for k, a in valid.items():
        others = [iou(a, b) for j, b in valid.items() if j != k]
        scores[k] = float(np.mean(sorted(others, reverse=True)[:max(MIN_VOTERS, 1)]))
    rank = sorted(scores, key=lambda k: (-round(scores[k], 2), PREFERENCE.index(k) if k in PREFERENCE else 99))
    chosen = rank[0]
    conf = scores[chosen]
    flags = sanity_flags(masks[chosen])
    if conf < AUTO_PASS_IOU:
        flags.append(f"metode tidak sepakat (kecocokan {conf:.0%}) - pilih manual")
    return QaResult(chosen, conf, scores, flags)
