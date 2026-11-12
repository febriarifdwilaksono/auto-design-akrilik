"""Build a CorelDRAW (.cdr) file from the sheet SVGs via COM automation.

Layers: CETAK (UV print), POTONG (laser cut, hairline red), INFO (numbers, not printed).
Requires CorelDRAW installed (detected: CorelDRAW.Application.26) and pywin32.
"""
from __future__ import annotations

from pathlib import Path

CDR_MILLIMETER = 3  # cdrUnit.cdrMillimeter


def build_cdr(svgs: dict[str, Path], width_mm: float, height_mm: float, margin_mm: float, out_cdr: Path, visible: bool = False) -> Path:
    import win32com.client  # Windows only

    app = win32com.client.Dispatch("CorelDRAW.Application.26")
    app.Visible = visible
    doc = app.CreateDocument()
    try:
        doc.Unit = CDR_MILLIMETER
        page = doc.ActivePage
        page.SizeWidth = width_mm
        page.SizeHeight = height_mm

        default_layer = page.ActiveLayer
        for name in ("info", "potong", "cetak"):  # created bottom-up; CETAK ends at the top
            layer = page.CreateLayer(name.upper())
            layer.Activate()
            opts = app.CreateStructImportOptions()
            layer.Import(str(svgs[name].resolve()), 0, opts)  # 0 = cdrAutoSense filter
            sel = app.ActiveSelectionRange
            # SVGs share identical registration marks, so aligning the bounding box aligns the layers.
            sel.LeftX = margin_mm
            sel.BottomY = margin_mm
            if name == "info":
                layer.Printable = False
        try:
            if default_layer.Shapes.Count == 0:
                default_layer.Delete()
        except Exception:
            pass

        out_cdr.parent.mkdir(parents=True, exist_ok=True)
        doc.SaveAs(str(out_cdr.resolve()), app.CreateStructSaveAsOptions())
    finally:
        doc.Close()
    return out_cdr
