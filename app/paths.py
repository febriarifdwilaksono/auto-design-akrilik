"""Working folders visible to the owner. Single source of truth for every agent, launcher and menu.

    DESIGN\\GANCI\\ORDER, HASIL, AGEN_LAIN\\<Nama>\\ORDER|HASIL
    DESIGN\\TUDING\\ORDER, HASIL, TEMPLATE
    KEUANGAN\\DATA, HASIL
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GANCI = Path("DESIGN") / "GANCI"
GANCI_ORDER = GANCI / "ORDER"
GANCI_HASIL = GANCI / "HASIL"
GANCI_LAIN = GANCI / "AGEN_LAIN"      # extra ganci agents: <Nama>/ORDER and <Nama>/HASIL

TUDING = Path("DESIGN") / "TUDING"
TUDING_ORDER = TUDING / "ORDER"
TUDING_HASIL = TUDING / "HASIL"
TUDING_TEMPLATE = TUDING / "TEMPLATE"

KEUANGAN_DATA = Path("KEUANGAN") / "DATA"
KEUANGAN_HASIL = Path("KEUANGAN") / "HASIL"
