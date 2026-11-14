"""Halaman Cek Manual (lokal, tanpa internet): http://127.0.0.1:8765

- Daftar order di DESIGN\\GANCI\\HASIL (dan AGEN_LAIN\\*\\HASIL), yang perlu dicek di atas.
- Per item: gambar perbandingan setiap metode potong; desainer klik pilihan.
- "Terapkan" menyimpan pilihan_manual.json lalu membuat ulang SVG/CDR order itu.
Only binds to localhost.
"""
from __future__ import annotations

import html
import json
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.paths import GANCI_HASIL, GANCI_LAIN

from .agent import CHOICES_FILE, run_order

ROOT = Path.cwd()
PORT = 8765
LABELS = {"human": "AI khusus orang", "color": "Warna latar", "birefnet": "AI BiRefNet", "birefnet_lite": "AI BiRefNet ringan",
          "birefnet_portrait": "AI potret (orang)", "ai_general": "AI umum", "ai_anime": "AI anime",
          "alpha": "Transparan asli", "box": "Kotak (latar tidak dihapus)"}
JOBS: dict[str, str] = {}  # order path -> status text

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2330;--mute:#667085;--line:#e3e6ea;--warn:#b54708;--warnbg:#fff4e5;--ok:#067647;--okbg:#ecfdf3;--acc:#2f6fed}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
header{background:var(--card);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;gap:16px;align-items:center}
header h1{font-size:18px;margin:0}main{padding:20px;max-width:1300px;margin:auto}
a{color:var(--acc);text-decoration:none}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:14px}
.tag{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600}
.warn{background:var(--warnbg);color:var(--warn)}.ok{background:var(--okbg);color:var(--ok)}
.opts{display:flex;flex-wrap:wrap;gap:12px;margin-top:10px}
.opt{border:2px solid var(--line);border-radius:10px;padding:8px;cursor:pointer;width:300px;background:#fafafa}
.opt img{width:100%;border-radius:6px;display:block}.opt input{margin-right:6px}
.opt:has(input:checked){border-color:var(--acc);background:#eef3ff}
.why{color:var(--warn);font-size:13px;margin:4px 0}.mute{color:var(--mute);font-size:13px}
button{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:10px 18px;font-size:15px;cursor:pointer}
table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid var(--line);text-align:left}
.tools{display:flex;gap:18px;flex-wrap:wrap;margin-top:10px}.pv{position:relative;width:260px}.pv img{width:100%;display:block;border-radius:6px}
.sh{position:absolute;inset:0;border-radius:6px;pointer-events:none}.sl{display:flex;align-items:center;gap:8px;margin:4px 0}.sl input{width:180px}
details{margin-top:10px}summary{cursor:pointer;color:var(--acc);font-weight:600}input[name^=size_]{padding:6px;border:1px solid var(--line);border-radius:6px}
.bar{position:sticky;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:12px 20px;display:flex;gap:12px;align-items:center;justify-content:flex-end}
"""


def order_dirs() -> list[Path]:
    roots = [ROOT / GANCI_HASIL] + sorted((ROOT / GANCI_LAIN).glob("*/HASIL"))
    out = []
    for r in roots:
        if r.exists():
            out += [p for p in r.iterdir() if (p / "_output" / "qa_state.json").exists()]
    return sorted(out, key=lambda p: (p / "_output" / "qa_state.json").stat().st_mtime, reverse=True)


def safe_order(rel: str) -> Path | None:
    p = (ROOT / rel).resolve()
    allowed = [d.resolve() for d in order_dirs()]
    return p if p in allowed else None


def page(title: str, body: str) -> bytes:
    return (f"<!doctype html><html lang=id><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>"
            f"<header><h1>Cek Manual Order</h1><a href='/'>Daftar order</a></header><main>{body}</main></body></html>").encode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet console
        pass

    def send(self, data: bytes, ctype="text/html; charset=utf-8", code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self.send(self.index())
        if u.path == "/order":
            d = safe_order(q.get("p", [""])[0])
            return self.send(self.order(d)) if d else self.send(b"order tidak ditemukan", code=404)
        if u.path == "/src":
            d = safe_order(q.get("p", [""])[0])
            f = (d / q.get("f", [""])[0]).resolve() if d else None
            if f and d.resolve() in f.parents and f.exists() and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
                ctype = "image/png" if f.suffix.lower() == ".png" else "image/jpeg"
                return self.send(f.read_bytes(), ctype)
            return self.send(b"", code=404)
        if u.path == "/img":
            d = safe_order(q.get("p", [""])[0])
            name = Path(q.get("f", [""])[0]).name
            f = d / "_output" / "review" / name if d else None
            if f and f.exists():
                return self.send(f.read_bytes(), "image/png")
            return self.send(b"", code=404)
        self.send(b"", code=404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        form = urllib.parse.parse_qs(self.rfile.read(n).decode())
        d = safe_order(form.get("p", [""])[0])
        if not d:
            return self.send(b"order tidak ditemukan", code=404)
        choices = {}
        for k, v in form.items():
            if not k.startswith("item_"):
                continue
            idx = k[5:]
            c = {"strategy": v[0]}
            crop = [float(form.get(f"crop_{idx}_{s}", ["0"])[0] or 0) / 100 for s in "tblr"]
            if any(crop):
                c["crop"] = crop
            size = form.get(f"size_{idx}", [""])[0].strip()
            if size and size != form.get(f"size0_{idx}", [""])[0]:
                c["size"] = size
            choices[idx] = c if len(c) > 1 else v[0]
        (d / "_output" / CHOICES_FILE).write_text(json.dumps(choices, indent=1), encoding="utf-8")
        key = str(d)
        JOBS[key] = "Sedang membuat ulang file... (biasanya < 2 menit)"

        def job():
            try:
                run_order(d, d.name, log_root=d.parent)
                JOBS[key] = "Selesai. File CDR & report sudah diperbarui."
            except Exception as e:
                JOBS[key] = f"Gagal: {e}"
        threading.Thread(target=job, daemon=True).start()
        self.send_response(303)
        self.send_header("Location", "/order?p=" + urllib.parse.quote(str(d.relative_to(ROOT))))
        self.end_headers()

    def index(self) -> bytes:
        rows = []
        for d in order_dirs():
            st = json.loads((d / "_output" / "qa_state.json").read_text(encoding="utf-8"))
            need = sum(i["needs_human"] for i in st["items"])
            tag = f"<span class='tag warn'>{need} perlu cek</span>" if need else "<span class='tag ok'>semua OK</span>"
            rel = urllib.parse.quote(str(d.relative_to(ROOT)))
            rows.append((need == 0, f"<tr><td><a href='/order?p={rel}'>{html.escape(d.name)}</a></td>"
                                    f"<td>{len(st['items'])} item</td><td>{tag}</td><td class=mute>{html.escape(str(d.parent.relative_to(ROOT)))}</td></tr>"))
        rows.sort(key=lambda r: r[0])
        body = self.stats() + ("<div class=card><table><tr><th>Order</th><th>Jumlah</th><th>Status</th><th>Folder</th></tr>"
                + "".join(r[1] for r in rows) + "</table></div>") if rows else "<div class=card>Belum ada order di DESIGN\\GANCI\\HASIL.</div>"
        return page("Daftar order", body)

    def stats(self) -> str:
        """Real error rate from DESIGN/GANCI/HASIL/_log_qa.csv.

        Gagal lolos = item yang agen loloskan otomatis (tidak ditandai) tetapi kemudian diganti desainer.
        """
        import csv
        first, last = {}, {}
        for log in [ROOT / GANCI_HASIL / "_log_qa.csv"] + list((ROOT / GANCI_LAIN).glob("*/HASIL/_log_qa.csv")):
            if not log.exists():
                continue
            with log.open(encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    k = (str(log.parent), r["order"], r["item"])
                    first.setdefault(k, r)
                    last[k] = r
        if not first:
            return ""
        auto = [k for k, r in first.items() if r["ditandai_cek"] == "0"]
        silent = [k for k in auto if last[k]["pilihan_final"] != first[k]["pilihan_otomatis"]]
        flagged = len(first) - len(auto)
        rate = (len(silent) / len(auto) * 100) if auto else 0.0
        cls = "ok" if rate < 1 else "warn"
        return (f"<div class=card><b>Akurasi nyata</b> (dari {len(first)} item yang pernah diproses)<br>"
                f"Lolos otomatis: {len(auto)} &nbsp;|&nbsp; Ditandai cek manual: {flagged} &nbsp;|&nbsp; "
                f"Lolos tapi ternyata salah: {len(silent)} &nbsp; <span class='tag {cls}'>tingkat gagal {rate:.1f}%</span>"
                f"<div class=mute>Kalau menemukan item 'OK' yang salah, buka ordernya dan pilih 'Hasil salah?' agar tercatat.</div></div>")

    def order(self, d: Path) -> bytes:
        st = json.loads((d / "_output" / "qa_state.json").read_text(encoding="utf-8"))
        rel = str(d.relative_to(ROOT))
        qrel = urllib.parse.quote(rel)
        parts = []
        if str(d) in JOBS:
            parts.append(f"<div class='card'><b>{html.escape(JOBS[str(d)])}</b> <a href='/order?p={qrel}'>muat ulang</a></div>")
        parts.append(f"<form method=post action='/apply'><input type=hidden name=p value='{html.escape(rel)}'>")
        items = sorted(st["items"], key=lambda i: not i["needs_human"])
        for it in items:
            idx = it["index"]
            tag = "<span class='tag warn'>PERLU CEK</span>" if it["needs_human"] else "<span class='tag ok'>OK</span>"
            why = "".join(f"<div class=why>• {html.escape(f)}</div>" for f in it["flags"])
            opts = []
            for alt in it["alternatives"]:
                img = f"/img?p={qrel}&f={idx:02d}_{alt}.png"
                chk = "checked" if alt == it["chosen"] else ""
                opts.append(f"<label class=opt><input type=radio name='item_{idx}' value='{alt}' {chk}>"
                            f"<b>{LABELS.get(alt, alt)}</b>{' (pilihan agen)' if alt == it['auto'] else ''}"
                            f"<img loading=lazy src='{img}' alt='{alt}'></label>")
            if len(it["alternatives"]) <= 1:
                opts.append(f"<label class=opt><input type=radio name='item_{idx}' value='?'>"
                            f"<b>Hasil salah? Tampilkan semua alternatif</b><div class=mute>Agen membuat ulang dengan semua metode, lalu item ini muncul lagi untuk dipilih.</div></label>")
            crop = [round(x * 100) for x in (it.get("crop") or [0, 0, 0, 0])]
            sliders = "".join(
                f"<label class=sl>{lab} <input type=range min=0 max=60 value={crop[n]} name='crop_{idx}_{s}' "
                f"oninput=\"prev({idx})\"><output>{crop[n]}%</output></label>"
                for n, (s, lab) in enumerate(zip("tblr", ["Atas", "Bawah", "Kiri", "Kanan"])))
            src = f"/src?p={qrel}&f={urllib.parse.quote(it['image'])}"
            tools = (f"<div class=tools><div class=pv id=pv{idx}><img src='{src}' alt=''><div class=sh id=sh{idx}></div></div>"
                     f"<div><b>Ukuran target</b> <input name='size_{idx}' value='{html.escape(it.get('size', ''))}' placeholder='mis. 5x5' size=8> cm"
                     f"<input type=hidden name='size0_{idx}' value='{html.escape(it.get('size', ''))}'>"
                     f"<div class=mute>Hasil sekarang: {it.get('result_cm', '')} cm. Ukuran = luas maks (lebar x tinggi).</div>"
                     f"<p><b>Potong bagian yang tidak diinginkan</b> (meja, piring, tulisan, dll.)</p>{sliders}"
                     f"<div class=mute>Area merah pada pratinjau akan dibuang dari hasil.</div></div></div>")
            parts.append(f"<div class=card><b>{idx:02d}. {html.escape(it['image'])}</b> {tag}{why}<div class=opts>{''.join(opts)}</div>"
                         f"<details {'open' if it['needs_human'] else ''}><summary>Ukuran &amp; potong manual</summary>{tools}</details></div>")
        parts.append("""<script>
function prev(i){const v=['t','b','l','r'].map(s=>+document.querySelector(`[name=crop_${i}_${s}]`).value);
document.querySelectorAll(`[name^=crop_${i}_]`).forEach(e=>e.nextElementSibling.value=e.value+'%');
const sh=document.getElementById('sh'+i);sh.style.boxShadow='none';
sh.style.borderTopWidth=v[0]+'%';sh.style.borderBottomWidth=v[1]+'%';}
document.querySelectorAll('.sh').forEach(sh=>{const i=sh.id.slice(2);
const upd=()=>{const g=s=>+document.querySelector(`[name=crop_${i}_${s}]`).value;
sh.style.top=0;sh.style.left=0;sh.style.right=0;sh.style.bottom=0;
sh.style.background=`linear-gradient(to bottom, rgba(220,38,38,.55) ${g('t')}%, transparent ${g('t')}%, transparent ${100-g('b')}%, rgba(220,38,38,.55) ${100-g('b')}%),
linear-gradient(to right, rgba(220,38,38,.55) ${g('l')}%, transparent ${g('l')}%, transparent ${100-g('r')}%, rgba(220,38,38,.55) ${100-g('r')}%)`;};
document.querySelectorAll(`[name^=crop_${i}_]`).forEach(e=>e.addEventListener('input',upd));upd();});
</script>""")
        parts.append("<div class=bar><span class=mute>Kiri: gambar asli. Kanan: hasil potong + garis laser merah.</span>"
                     "<button type=submit>Terapkan &amp; buat ulang CDR</button></div></form>")
        return page(d.name, "".join(parts))


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Halaman Cek Manual: {url}  (tutup jendela ini untuk berhenti)")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
