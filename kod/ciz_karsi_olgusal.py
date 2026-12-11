"""
Deney 04 grafigi: karsi-olgusal degisiklikler, basarisizlik haritasi uzerinde

Her basarisiz senaryodan iki ok cikar: ana yol talebi azaltilirsa (yatay ok)
ve sola donus orani azaltilirsa (dikey ok) basarisizligin kalktigi nokta.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.ticker import FuncFormatter

PROJE = Path(__file__).resolve().parent.parent
SONUC = PROJE / "deneyler" / "04_karsi_olgusal" / "sonuclar.csv"
IZGARA = PROJE / "deneyler" / "02_izgara_tarama" / "ozet.csv"
SEKIL = PROJE / "sekiller"
KONTROL = "aracalgilamali"

RENK = LinearSegmentedColormap.from_list(
    "kritiklik", ["#a11d1e", "#ec4647", "#efefef", "#257de0", "#174a87"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

g = pd.read_csv(IZGARA)
g = g[g["kontrol"] == KONTROL].copy()
g["r"] = g["ort_kritiklik"].clip(-1, 1)
tablo = g.pivot(index="sol_oran", columns="ana_talep", values="r").sort_index()
k = pd.read_csv(SONUC).dropna(subset=["sinir"])

fig, ax = plt.subplots(figsize=(7, 4.8), constrained_layout=True)
im = ax.pcolormesh(tablo.columns, tablo.index, tablo.values, cmap=RENK,
                   norm=TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1),
                   shading="nearest", edgecolors="white", linewidth=0.5, alpha=0.55)
ax.contour(tablo.columns, tablo.index, tablo.values, levels=[0],
           colors="black", linewidths=1.5)

for _, s in k.iterrows():
    x0, y0 = s["ana0"], s["sol0"]
    x1, y1 = (s["sinir"], y0) if s["degisken"] == "ana_talep" else (x0, s["sinir"])
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color="#1d1d1d", lw=1.8,
                                shrinkA=6, shrinkB=0))
    ax.scatter([x1], [y1], s=36, color="white", edgecolors="#1d1d1d", zorder=4)
    etiket = (f"−%{s['yuzde_degisim']:.0f}").replace(".", ",")
    ax.annotate(etiket, xy=((x0 + x1) / 2, (y0 + y1) / 2), fontsize=8.5,
                xytext=(0, 5) if s["degisken"] == "ana_talep" else (5, 0),
                textcoords="offset points",
                ha="center" if s["degisken"] == "ana_talep" else "left",
                va="bottom" if s["degisken"] == "ana_talep" else "center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
senaryolar = k[["ana0", "sol0"]].drop_duplicates()
ax.scatter(senaryolar["ana0"], senaryolar["sol0"], s=60, color="#a11d1e",
           edgecolors="white", linewidths=1.5, zorder=5, label="Başarısız senaryo")
ax.scatter([], [], s=36, color="white", edgecolors="#1d1d1d",
           label="Başarısızlığın kalktığı nokta")

ax.set_xlabel("Ana yol talebi (araç/saat/yön)")
ax.set_ylabel("Sola dönüş oranı")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
for kenar in ("top", "right"):
    ax.spines[kenar].set_visible(False)
ax.legend(loc="lower left", frameon=True, framealpha=0.9, edgecolor="none")
cb = fig.colorbar(im, ax=ax, shrink=0.9, ticks=[-1, 0, 1])
cb.set_label("Kritiklik puanı r")
cb.ax.set_yticklabels(["≤ −1", "0", "1"])

SEKIL.mkdir(exist_ok=True)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"karsi_olgusal.{u}", dpi=300)
print("Kaydedildi:", SEKIL / "karsi_olgusal.png")
