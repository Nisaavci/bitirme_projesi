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
    ort = tablo.mean(axis=1)
    ga = 1.96 * tablo.std(axis=1).fillna(0) / np.sqrt(tablo.shape[1])   # %95 guven araligi
    ax.plot(tablo.index, ort, color=RENKLER[y], lw=2, label=ADLAR[y])
    ax.fill_between(tablo.index, ort - ga, ort + ga, color=RENKLER[y], alpha=0.15, lw=0)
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

# ---------- Ozet tablo ve istatistik testleri ----------
from scipy.stats import kruskal, mannwhitneyu

o["ilk_basarisizlik_sim"] = pd.to_numeric(o["ilk_basarisizlik_sim"], errors="coerce")
OLCUTLER = {"bulunan_basarisiz": "Bulunan başarısız senaryo",
            "ilk_basarisizlik_sim": "İlk başarısızlığa kadar simülasyon",
            "sinir_dogrulugu": "Sınır doğruluğu"}
tab = o.groupby("yontem")[list(OLCUTLER)].agg(["mean", "std"]).reindex(list(ADLAR)).round(3)
tab.to_csv(KLASOR / "karsilastirma_tablosu.csv")

testler = []
for olcut in OLCUTLER:
    gruplar = [o[o.yontem == y][olcut].dropna().values for y in ADLAR]
    if all(len(g) >= 2 for g in gruplar):
        H, p = kruskal(*gruplar)
        testler.append({"olcut": olcut, "test": "Kruskal-Wallis (4 yontem)",
                        "karsilastirma": "hepsi", "istatistik": round(H, 3), "p": p})
    temel = o[o.yontem == "rastgele"][olcut].dropna().values
    for y in ["lhs", "bayesci", "evrimsel"]:
        g = o[o.yontem == y][olcut].dropna().values
        if len(g) >= 2 and len(temel) >= 2:
            U, p = mannwhitneyu(g, temel, alternative="two-sided")
            testler.append({"olcut": olcut, "test": "Mann-Whitney U",
                            "karsilastirma": f"{y} - rastgele", "istatistik": round(U, 1), "p": p})
testler = pd.DataFrame(testler)
if not testler.empty:
    testler["anlamli_(p<0.05)"] = testler["p"] < 0.05
    testler["p"] = testler["p"].map(lambda v: f"{v:.2e}")
testler.to_csv(KLASOR / "istatistik_testleri.csv", index=False)

# Olcutlerin dagilimi (kutu grafigi)
fig, eksenler = plt.subplots(1, 3, figsize=(11, 3.8), constrained_layout=True)
for ax, (olcut, ad) in zip(eksenler, OLCUTLER.items()):
    veri = [o[o.yontem == y][olcut].dropna().values for y in ADLAR]
    kutu = ax.boxplot(veri, widths=0.55, patch_artist=True, showfliers=False,
                      medianprops=dict(color="#1d1d1d", lw=1.5))
    for parca, y in zip(kutu["boxes"], ADLAR):
        parca.set_facecolor(RENKLER[y]); parca.set_alpha(0.35); parca.set_edgecolor(RENKLER[y])
    for i, (v, y) in enumerate(zip(veri, ADLAR), start=1):
        x = i + np.random.default_rng(i).uniform(-0.12, 0.12, len(v))
        ax.scatter(x, v, s=14, color=RENKLER[y], zorder=3)
    ax.set_xticks(range(1, len(ADLAR) + 1), ["Rastgele", "Latin\nhiperküp", "Bayesçi", "Evrimsel"])
    ax.set_title(ad, fontsize=10)
    # Ondalik basamak sayisi degere gore (0,92 gibi degerler tek basamaga yuvarlanmasin)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    ax.grid(axis="y", color="#e5e5e5")
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"arama_olcutler.{u}", dpi=300)

pd.set_option("display.width", 160)
print(tab.to_string())
print()
print(testler.to_string(index=False))
print("Sekiller ve tablolar kaydedildi:", SEKIL)
