"""Auto design Akrilik - one simple window: DESIGN (ganci, tuding) and KEUANGAN.

Run: .venv\\Scripts\\pythonw.exe -m app.menu
"""
from __future__ import annotations

import os
import subprocess
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox

from app import paths as P

ROOT = Path(__file__).resolve().parent.parent
REPO_RELEASES = "https://github.com/febriarifdwilaksono/auto-design-akrilik/releases/latest"

BG, CARD, TEXT, MUTED = "#f4f5f7", "#ffffff", "#1f2329", "#6b7280"
GANCI, TUDING, KEUANGAN, GREEN, RED = "#2563eb", "#7c3aed", "#0d9488", "#16a34a", "#dc2626"


def agent_running(done_dir) -> bool:
    """An agent holds a lock on <done>/.agent.lock while it runs."""
    lock = ROOT / done_dir / ".agent.lock"
    if not lock.exists():
        return False
    import msvcrt
    try:
        fd = os.open(lock, os.O_RDWR)
    except OSError:
        return True
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def open_path(rel):
    p = ROOT / rel
    if not p.exists():
        if "." not in Path(rel).name:
            p.mkdir(parents=True, exist_ok=True)
        else:
            messagebox.showerror("Auto design Akrilik", f"File tidak ditemukan:\n{p}")
            return
    os.startfile(p)


def run_bat(name: str):
    p = ROOT / "scripts" / name
    if not p.exists():
        messagebox.showerror("Auto design Akrilik", f"{name} tidak ada. Jalankan INSTAL lagi.")
        return
    subprocess.Popen(["cmd", "/c", "start", "", str(p)], cwd=ROOT, shell=False)


def run_install():
    subprocess.Popen(["cmd", "/c", "start", "", str(ROOT / "install.bat")], cwd=ROOT, shell=False)


class Menu(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Auto design Akrilik")
        self.configure(bg=BG)
        self.resizable(False, False)
        tk.Label(self, text="Auto design Akrilik", font=("Segoe UI", 20, "bold"), bg=BG, fg=TEXT).pack(pady=(16, 0))
        tk.Label(self, text="1) Nyalakan agen   2) Taruh order   3) Ambil hasil", font=("Segoe UI", 11),
                 bg=BG, fg=MUTED).pack(pady=(2, 10))
        self.status = {}
        top = tk.Frame(self, bg=BG)
        top.pack(padx=16, pady=4)
        design = tk.Frame(top, bg=BG)
        design.pack(side="left", anchor="n", padx=(0, 12))
        self._section(design, "AGEN DESIGN")
        row = tk.Frame(design, bg=BG)
        row.pack()
        self._card(row, "GANCI", GANCI, P.GANCI_HASIL, "ganci_agen.bat", [
            ("2. Taruh Order (folder invoice)", lambda: open_path(P.GANCI_ORDER)),
            ("3. Lihat Hasil (1 file Corel)", lambda: open_path(P.GANCI_HASIL)),
            ("Cek Manual (yang ditandai CEK)", lambda: run_bat("ganci_cek_manual.bat")),
            ("Gabung Lembar 90x60", lambda: run_bat("ganci_gabung.bat")),
            ("Tambah Agen Ganci Baru", lambda: run_bat("tambah_agen_ganci.bat")),
        ]).pack(side="left", padx=8, anchor="n")
        self._card(row, "TUDING", TUDING, P.TUDING_HASIL, "tuding_agen.bat", [
            ("2. Taruh Order", lambda: open_path(P.TUDING_ORDER)),
            ("3. Lihat Hasil", lambda: open_path(P.TUDING_HASIL)),
            ("Template Copas (teks)", lambda: open_path(P.TUDING_TEMPLATE / "TEMPLATE_COPAS_TUDING.txt")),
            ("Buat Order Baru (Excel)", lambda: run_bat("tuding_order_baru.bat")),
            ("Contoh Format Excel", lambda: open_path(P.TUDING_TEMPLATE / "CONTOH_ORDER_TUDING.xlsx")),
            ("Folder Template Corel", lambda: open_path(P.TUDING_TEMPLATE)),
        ]).pack(side="left", padx=8, anchor="n")
        finance = tk.Frame(top, bg=BG)
        finance.pack(side="left", anchor="n")
        self._section(finance, "AGEN KEUANGAN")
        row = tk.Frame(finance, bg=BG)
        row.pack()
        self._card(row, "KEUANGAN", KEUANGAN, None, None, [
            ("Rekap Bulanan Semua Toko", lambda: run_bat("keuangan_bulanan.bat")),
            ("Laba Shopee (export Pesanan Saya)", lambda: run_bat("keuangan_shopee.bat")),
            ("Potongan Marketplace (EasyBoss)", lambda: run_bat("keuangan_potongan.bat")),
            ("Rekap dari Spreadsheet", lambda: run_bat("keuangan_rekap.bat")),
            ("Folder Data", lambda: open_path(P.KEUANGAN_DATA)),
            ("Folder Hasil", lambda: open_path(P.KEUANGAN_HASIL)),
        ]).pack(side="left", padx=8, anchor="n")
        foot = tk.Frame(self, bg=BG)
        foot.pack(fill="x", padx=24, pady=(10, 16))
        for txt, cmd in (("Panduan", lambda: open_path("BACA_DULU.txt")),
                         ("Cek Update", lambda: webbrowser.open(REPO_RELEASES)),
                         ("Instal / Perbaiki", lambda: run_install())):
            tk.Button(foot, text=txt, command=cmd, font=("Segoe UI", 10), relief="flat", bg="#e5e7eb",
                      activebackground="#d1d5db", padx=12, pady=4, cursor="hand2").pack(side="left", padx=4)
        self._refresh()

    def _section(self, parent, title):
        tk.Label(parent, text=title, font=("Segoe UI", 12, "bold"), bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=10, pady=(0, 4))

    def _card(self, parent, title, color, done_dir, bat, buttons):
        f = tk.Frame(parent, bg=CARD, highlightbackground="#e5e7eb", highlightthickness=1)
        tk.Label(f, text=title, font=("Segoe UI", 16, "bold"), bg=CARD, fg=color).pack(pady=(12, 2))
        if bat is None:  # no background agent (finance tools run on demand)
            tk.Frame(f, bg=CARD, height=4).pack()
            for txt, cmd in buttons:
                tk.Button(f, text=txt, command=cmd, font=("Segoe UI", 11), bg="#f3f4f6", fg=TEXT, relief="flat",
                          activebackground="#e5e7eb", width=30, pady=6, cursor="hand2").pack(padx=16, pady=3)
            tk.Frame(f, bg=CARD, height=10).pack()
            return f
        st = tk.Label(f, font=("Segoe UI", 10, "bold"), bg=CARD)
        st.pack()
        self.status[done_dir] = st
        tk.Button(f, text="1. Nyalakan Agen", command=lambda: self._start(done_dir, bat),
                  font=("Segoe UI", 12, "bold"), bg=color, fg="white", activebackground=color,
                  activeforeground="white", relief="flat", width=28, pady=8, cursor="hand2").pack(padx=16, pady=(8, 6))
        for txt, cmd in buttons:
            tk.Button(f, text=txt, command=cmd, font=("Segoe UI", 11), bg="#f3f4f6", fg=TEXT, relief="flat",
                      activebackground="#e5e7eb", width=30, pady=6, cursor="hand2").pack(padx=16, pady=3)
        tk.Frame(f, bg=CARD, height=10).pack()
        return f

    def _start(self, done_dir, bat):
        if agent_running(done_dir):
            messagebox.showinfo("Auto design Akrilik", "Agen ini sudah menyala.")
            return
        run_bat(bat)
        self.after(3000, self._refresh)

    def _refresh(self):
        for d, lbl in self.status.items():
            on = agent_running(d)
            lbl.config(text="● MENYALA" if on else "● MATI - klik Nyalakan Agen", fg=GREEN if on else RED)
        self.after(5000, self._refresh)


if __name__ == "__main__":
    Menu().mainloop()
