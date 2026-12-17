"""
Deney 07 grafikleri ve istatistik testleri

(a) arama_koridor_butce   : harcanan butceye gore bulunan basarisiz senaryo sayisi
                            (tekrarlarin ortalamasi ve %95 guven araligi)
(b) arama_koridor_olcutler: dort olcutun tekrarlar arasindaki dagilimi (kutu grafigi)
(c) karsilastirma_tablosu.csv ve istatistik_testleri.csv
    - Kruskal-Wallis: dort yontem arasinda fark var mi?
    - Mann-Whitney U: her yontem rastgele aramadan farkli mi?
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu

import sys

# python kod\ciz_arama_koridor.py           -> Deney 07 (arac algilamali)
# python kod\ciz_arama_koridor.py gecikme   -> Saglamlik testi 4 (gecikme temelli)
KONTROL = sys.argv[1] if len(sys.argv) > 1 else "aracalgilamali"
EK = "" if KONTROL == "aracalgilamali" else f"_{KONTROL}"
PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / f"07_koridor_arama{EK}"
SEKIL = PROJE / "sekiller"

ADLAR = {"rastgele": "Rastgele", "lhs": "Latin hiperküp",
         "bayesci": "Bayesçi", "evrimsel": "Evrimsel"}
RENKLER = {"rastgele": "#8a8a8a", "lhs": "#257de0",
           "bayesci": "#ec4647", "evrimsel": "#e8a30f"}
OLCUTLER = {"bulunan_basarisiz": "Bulunan başarısız senaryo",
            "cesitlilik": "Çeşitlilik (farklı bölge sayısı)",
            "ilk_basarisizlik_sim": "İlk başarısızlığa kadar simülasyon",
            "sinir_dogrulugu": "Sınır doğruluğu"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
virgul = plt.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

d = pd.read_csv(KLASOR / "degerlendirmeler.csv")
o = pd.read_csv(KLASOR / "ozet.csv")
o["ilk_basarisizlik_sim"] = pd.to_numeric(o["ilk_basarisizlik_sim"], errors="coerce")
SEKIL.mkdir(exist_ok=True)

# ---------- (a) Butce egrisi ----------
fig, ax = plt.subplots(figsize=(6.5, 4), constrained_layout=True)
for y in ADLAR:
    t = d[d.yontem == y].sort_values(["tekrar", "sira"]).copy()
    t["kumulatif"] = t.groupby("tekrar")["basarisiz"].cumsum()
    tab = t.pivot(index="simulasyon", columns="tekrar", values="kumulatif")
    ort = tab.mean(axis=1)
    ga = 1.96 * tab.std(axis=1).fillna(0) / np.sqrt(tab.shape[1])   # %95 guven araligi
    ax.plot(tab.index, ort, color=RENKLER[y], lw=2, label=ADLAR[y])
    ax.fill_between(tab.index, ort - ga, ort + ga, color=RENKLER[y], alpha=0.15, lw=0)
ax.set_xlabel("Harcanan simülasyon sayısı")
ax.set_ylabel("Bulunan başarısız senaryo sayısı")
ax.grid(axis="y", color="#e5e5e5")
for k in ("top", "right"):
    ax.spines[k].set_visible(False)
ax.legend(frameon=False)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"arama_koridor_butce{EK}.{u}", dpi=300)

# ---------- (b) Olcutlerin dagilimi ----------
fig, eksenler = plt.subplots(1, 4, figsize=(14, 3.8), constrained_layout=True)
for ax, (olcut, ad) in zip(eksenler, OLCUTLER.items()):
    veri = [o[o.yontem == y][olcut].dropna().values for y in ADLAR]
    kutu = ax.boxplot(veri, widths=0.55, patch_artist=True, showfliers=False,
                      medianprops=dict(color="#1d1d1d", lw=1.5))
    for parca, y in zip(kutu["boxes"], ADLAR):
        parca.set_facecolor(RENKLER[y]); parca.set_alpha(0.35); parca.set_edgecolor(RENKLER[y])
    for i, (v, y) in enumerate(zip(veri, ADLAR), start=1):
        x = i + np.random.default_rng(i).uniform(-0.12, 0.12, len(v))
        ax.scatter(x, v, s=14, color=RENKLER[y], zorder=3)
    ax.set_xticks(range(1, len(ADLAR) + 1), list(ADLAR.values()), rotation=20)
    ax.set_title(ad, fontsize=10)
    ax.yaxis.set_major_formatter(virgul)
    ax.grid(axis="y", color="#e5e5e5")
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"arama_koridor_olcutler{EK}.{u}", dpi=300)

# ---------- (c) Tablolar ve istatistik testleri ----------
tablo = o.groupby("yontem")[list(OLCUTLER)].agg(["mean", "std"]).reindex(list(ADLAR)).round(3)
tablo.to_csv(KLASOR / "karsilastirma_tablosu.csv")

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

pd.set_option("display.width", 160)
print(tablo.to_string())
print()
print(testler.to_string(index=False))
print("\nSekiller ve tablolar kaydedildi.")
