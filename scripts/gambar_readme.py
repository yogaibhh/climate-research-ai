"""Buat gambar untuk README dari hasil cek kubus (tanpa internet, tanpa file NetCDF).

Jalankan: python scripts/gambar_readme.py
Masukan : results/kubus/cek_kubus.json
Hasil   : docs/gambar/pola-musim.png, docs/gambar/tren-suhu.png
Butuh   : matplotlib (lihat requirements-dev.txt)
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from _paths import ROOT, RESULTS_KUBUS

OUT = ROOT / "docs" / "gambar"
OUT.mkdir(parents=True, exist_ok=True)
CK = json.load(open(RESULTS_KUBUS / "cek_kubus.json"))

TEKS, TEKS2, GARIS = "#191919", "#666666", "#e5e5e5"
SERI = ["#257de0", "#f47230", "#00b894"]   # slot kategori 1-3 (biru, oranye, aqua)
plt.rcParams.update({"font.size": 11, "axes.edgecolor": GARIS, "axes.labelcolor": TEKS2,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "text.color": TEKS})

def rapikan(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GARIS, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)

# 1. pola musim hujan: tiga rezim
m = CK["4_musim"]
bln = list(m["Jawa_darat_normal_bulanan_mm"].keys())
seri = [("Jawa (rata-rata darat): monsun", m["Jawa_darat_normal_bulanan_mm"]),
        ("Ambon: lokal, puncak Mei–Jun", m["Ambon_normal_bulanan_mm"]),
        ("Pontianak: ekuatorial, dua puncak", m["Pontianak_normal_bulanan_mm"])]
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
x = np.arange(12)
for (nama, d), c in zip(seri, SERI):
    ax.plot(x, [d[b] for b in bln], color=c, linewidth=2, marker="o", markersize=4, label=nama)
ax.set_xticks(x, bln)
ax.set_ylabel("curah hujan bulanan (mm)")
ax.set_ylim(0, 460)
rapikan(ax)
ax.legend(frameon=False, loc="upper center", ncol=1, fontsize=10, bbox_to_anchor=(0.5, 1.0))
ax.set_title("Tiga pola musim hujan Indonesia di kubus ERA5 (normal 1991–2020)", loc="left", fontsize=12, color=TEKS)
fig.text(0.01, 0.01, "Sumber: ERA5 via ARCO-ERA5, hari WIB. Contains modified Copernicus Climate Change Service information.",
         fontsize=8, color=TEKS2)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "pola-musim.png", facecolor="white")
plt.close(fig)

# 2. tren suhu rata-rata darat Indonesia
t = CK["6_tren_suhu_darat"]
th = np.array([int(k) for k in t["per_tahun"]]); v = np.array(list(t["per_tahun"].values()))
a, b = np.polyfit(th, v, 1)
fig, ax = plt.subplots(figsize=(8, 4.0), dpi=150)
ax.plot(th, v, color=SERI[0], linewidth=2, marker="o", markersize=4)
ax.plot(th, a * th + b, color=TEKS2, linewidth=1.2, linestyle="--")
ax.text(th[-1], 24.35, f"garis putus-putus = tren linear, +{t['degC_per_dekade']:.2f} °C per dekade", ha="right", color=TEKS2, fontsize=10)
ax.annotate(f"{v[0]:.1f} °C", xy=(th[0], v[0]), xytext=(0, -18), textcoords="offset points", ha="center", fontsize=10)
ax.annotate(f"{v[-1]:.1f} °C", xy=(th[-1], v[-1]), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
ax.set_ylabel("suhu 2 m rata-rata darat (°C)")
ax.set_ylim(24.2, 26.4)
rapikan(ax)
ax.set_title("Suhu rata-rata daratan Indonesia menurut ERA5, 1991–2024", loc="left", fontsize=12, color=TEKS)
fig.text(0.01, 0.01, "Sel darat (fraksi darat ≥ 0,5), bobot cos(lintang). Angka ERA5, belum dibandingkan dengan BMKG.",
         fontsize=8, color=TEKS2)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "tren-suhu.png", facecolor="white")
plt.close(fig)
print("gambar ditulis ke", OUT)
