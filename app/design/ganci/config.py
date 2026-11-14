"""Keychain (ganci) job settings. All lengths in millimetres."""
from dataclasses import dataclass


@dataclass
class GanciSpec:
    max_area_mm2: float = 2500.0   # finished keychain bounding box <= 25 cm2 (e.g. 5x5, 3x8 cm)
    max_side_mm: float = 90.0      # safety cap for very elongated artwork
    cut_offset_mm: float = 2.0     # cut line distance outside the artwork edge
    hole_diameter_mm: float = 2.0  # ring hole (owner: 2 mm)
    hole_tab_mm: float = 2.5       # material ring around the hole
    print_dpi: int = 300
    min_dpi: int = 200             # final print dpi below this is flagged
    remove_background: bool = True
    upscale: bool = True           # HD upscale + detail (off in fast tests)


@dataclass
class SheetSpec:
    width_mm: float = 900.0
    height_mm: float = 600.0
    margin_mm: float = 10.0
    gap_mm: float = 4.0
    production: str = "cut_then_print"  # cut first, then UV print on the same layout
