"""
Deney 03 grafikleri: arama yontemlerinin karsilastirilmasi

(a) Butce harcandikca bulunan basarisiz senaryo sayisi (tekrarlarin ortalamasi)
(b) Her yontemin bir tekrarda denedigi senaryolar, gercek basarisizlik
    haritasinin (Deney 02) uzerinde
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "03_arama"
IZGARA = PROJE / "deneyler" / "02_izgara_tarama" / "ozet.csv"
SEKIL = PROJE / "sekiller"
KONTROL = "aracalgilamali"

ADLAR = {"rastgele": "Rastgele arama", "lhs": "Latin hiperküp",
         "bayesci": "Bayesçi optimizasyon", "evrimsel": "Evrimsel arama"}
RENKLER = {"rastgele": "#8a8a8a", "lhs": "#257de0",
           "bayesci": "#ec4647", "evrimsel": "#e8a30f"}
virgul = FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

d = pd.read_csv(KLASOR / "degerlendirmeler.csv")
o = pd.read_csv(KLASOR / "ozet.csv")
g = pd.read_csv(IZGARA)
g = g[g["kontrol"] == KONTROL]

# ---------- (a) Butce - bulunan basarisiz senaryo ----------
fig, ax = plt.subplots(figsize=(6.5, 4), constrained_layout=True)
for y in ADLAR:
    t = d[d["yontem"] == y].sort_values("sira").copy()
    t["kumulatif"] = t.groupby("tekrar")["basarisiz"].cumsum()
    tablo = t.pivot(index="simulasyon", columns="tekrar", values="kumulatif")
    ort, std = tablo.mean(axis=1), tablo.std(axis=1)
    ax.plot(tablo.index, ort, color=RENKLER[y], lw=2, label=ADLAR[y])
    ax.fill_between(tablo.index, ort - std, ort + std, color=RENKLER[y], alpha=0.15, lw=0)
ax.set_xlabel("Harcanan simülasyon sayısı")
ax.set_ylabel("Bulunan başarısız senaryo sayısı")
ax.grid(axis="y", color="#e5e5e5")
for k in ("top", "right"):
    ax.spines[k].set_visible(False)
ax.legend(frameon=False)
SEKIL.mkdir(exist_ok=True)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"arama_butce_egrisi.{u}", dpi=300)

# ---------- (b) Denenen noktalar, gercek harita uzerinde ----------
tablo = g.pivot(index="sol_oran", columns="ana_talep", values="basarisiz").sort_index()
fig, eksenler = plt.subplots(1, 4, figsize=(14, 3.8), sharey=True, constrained_layout=True)
for ax, y in zip(eksenler, ADLAR):
    ax.pcolormesh(tablo.columns, tablo.index, tablo.values.astype(float),
                  cmap=plt.matplotlib.colors.ListedColormap(["#dbe9f9", "#f6d3d3"]),
                  shading="nearest", edgecolors="white", linewidth=0.5)
    t = d[(d["yontem"] == y) & (d["tekrar"] == 0)]
    ax.scatter(t["ana_talep"], t["sol_oran"], s=40,
               c=np.where(t["basarisiz"], "#a11d1e", "#174a87"),
               edgecolors="white", linewidths=1.5, zorder=3)
    ax.set_title(ADLAR[y])
    ax.set_xlabel("Ana yol talebi (araç/saat/yön)")
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
eksenler[0].set_ylabel("Sola dönüş oranı")
eksenler[0].yaxis.set_major_formatter(virgul)
isaret = [Line2D([], [], marker="o", ls="", color="#a11d1e", label="Denenen: başarısız"),
          Line2D([], [], marker="o", ls="", color="#174a87", label="Denenen: başarılı"),
          plt.Rectangle((0, 0), 1, 1, color="#f6d3d3", label="Gerçek başarısız bölge"),
          plt.Rectangle((0, 0), 1, 1, color="#dbe9f9", label="Gerçek güvenli bölge")]
fig.legend(handles=isaret, loc="outside lower center", ncol=4, frameon=False)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"arama_noktalari.{u}", dpi=300)

# ---------- Ozet tablo ----------
tab = o.groupby("yontem").agg(
    bulunan_basarisiz=("bulunan_basarisiz", "mean"),
    bulunan_std=("bulunan_basarisiz", "std"),
    ilk_basarisizlik=("ilk_basarisizlik_sim", "mean"),
    sinir_dogrulugu=("sinir_dogrulugu", "mean"),
    dogruluk_std=("sinir_dogrulugu", "std"),
).reindex(list(ADLAR)).round(3)
tab.to_csv(KLASOR / "karsilastirma_tablosu.csv")
print(tab.to_string())
print("Sekiller kaydedildi:", SEKIL)
