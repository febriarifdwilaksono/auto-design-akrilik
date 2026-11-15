"""Shared CorelDRAW COM entry point for the design agents (ganci, tuding)."""
from __future__ import annotations

# Newest first; the plain ProgID points at whatever version is registered as current.
PROG_IDS = ("CorelDRAW.Application.27", "CorelDRAW.Application.26", "CorelDRAW.Application")


def corel_app():
    """Running/new CorelDRAW instance, whichever installed version answers first."""
    import pywintypes
    import win32com.client  # Windows only

    last = None
    for pid in PROG_IDS:
        try:
            return win32com.client.Dispatch(pid)
        except pywintypes.com_error as e:
            last = e
    raise RuntimeError(f"CorelDRAW tidak ditemukan ({', '.join(PROG_IDS)}): {last}")
