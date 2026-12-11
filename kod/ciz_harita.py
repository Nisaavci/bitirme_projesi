"""
Basarisizlik siniri haritasi (Deney 02 sonuclarindan)

Her kontrol yontemi icin talep x sola donus orani duzleminde ortalama
kritiklik puanini cizer. Kalin siyah cizgi r = 0, yani basarisizlik sinirdir.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

PROJE = Path(__file__).resolve().parent.parent
OZET = PROJE / "deneyler" / "02_izgara_tarama" / "ozet.csv"
SEKIL = PROJE / "sekiller"

ADLAR = {"sabit": "Sabit zamanlı",
         "aracalgilamali": "Araç algılamalı",
         "gecikme": "Gecikme temelli"}

# Iki renkli (iraksak) skala: kirmizi = basarisiz, gri = sinir, mavi = guvenli
RENK = LinearSegmentedColormap.from_list(
    "kritiklik", ["#a11d1e", "#ec4647", "#efefef", "#257de0", "#174a87"])

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

df = pd.read_csv(OZET)
df["r"] = df["ort_kritiklik"].clip(-1, 1)   # renk olcegi icin -1..1 arasina sinirla

fig, eksenler = plt.subplots(1, 3, figsize=(12, 4), sharey=True,
                             constrained_layout=True)
norm = TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1)

for ax, (kod, ad) in zip(eksenler, ADLAR.items()):
    tablo = (df[df["kontrol"] == kod]
             .pivot(index="sol_oran", columns="ana_talep", values="r")
             .sort_index())
    x, y, z = tablo.columns.values, tablo.index.values, tablo.values
    im = ax.pcolormesh(x, y, z, cmap=RENK, norm=norm, shading="nearest",
                       edgecolors="white", linewidth=0.5)
    ax.contour(x, y, z, levels=[0], colors="black", linewidths=2)
    ax.set_title(ad)
    ax.set_xlabel("Ana yol talebi (araç/saat/yön)")
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)

eksenler[0].set_ylabel("Sola dönüş oranı")
# Turkce ondalik ayirici: 0.1 yerine 0,1
eksenler[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
cb = fig.colorbar(im, ax=eksenler, shrink=0.9, ticks=[-1, -0.5, 0, 0.5, 1])
cb.set_label("Kritiklik puanı r  (r < 0: başarısız)")
cb.ax.set_yticklabels(["≤ −1", "−0,5", "0", "0,5", "1"])

SEKIL.mkdir(exist_ok=True)
for uzanti in ("png", "pdf"):
    fig.savefig(SEKIL / f"basarisizlik_haritasi.{uzanti}", dpi=300)
print("Kaydedildi:", SEKIL / "basarisizlik_haritasi.png")
