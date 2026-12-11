"""
Deney 05 grafigi: kaza ve serit kapanmasinin kritiklik puanina etkisi

Her satir bir olay, her nokta bir talep seviyesi. Dikey kesikli cizgi r = 0,
yani basarisizlik siniri; solunda kalan senaryolar basarisizdir.
Iki panel: sabit zamanli ve arac algilamali kontrol.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
VERI = PROJE / "deneyler" / "05_olay_testi" / "ozet.csv"
SEKIL = PROJE / "sekiller"

OLAYLAR = {"olay_yok": "Olay yok",
           "serit_kapanmasi": "Şerit kapanması (giriş, sürekli)",
           "kaza_1serit_30dk": "Kaza: 1 şerit, 30 dk",
           "kaza_tam_2dk": "Kaza: yol tamamen kapalı, 2 dk",
           "kaza_tam_5dk": "Kaza: yol tamamen kapalı, 5 dk"}
KONTROLLER = {"sabit": "Sabit zamanlı", "aracalgilamali": "Araç algılamalı"}
# Talep seviyeleri: tek renk tonu, acik -> koyu (sira bilgisi)
TALEP_RENK = {600: "#9ec5f4", 800: "#257de0", 1000: "#174a87"}
ALT_SINIR = -1.0
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

d = pd.read_csv(VERI)
fig, eksenler = plt.subplots(1, 2, figsize=(11, 4), sharey=True, constrained_layout=True)
satirlar = list(OLAYLAR)[::-1]          # "Olay yok" en ustte

for ax, (kod, ad) in zip(eksenler, KONTROLLER.items()):
    ax.axvspan(ALT_SINIR - 0.15, 0, color="#fbeaea", zorder=0)
    ax.axvline(0, color="#1d1d1d", lw=1, ls="--", zorder=1)
    for i, olay in enumerate(satirlar):
        ax.axhline(i, color="#ececec", lw=0.8, zorder=0)
        for j, (talep, renk) in enumerate(TALEP_RENK.items()):
            s = d[(d.kontrol == kod) & (d.olay == olay) & (d.ana_talep == talep)]
            r = float(s["ort_kritiklik"].iloc[0])
            x = max(r, ALT_SINIR)
            y = i + (j - 1) * 0.18
            ax.scatter(x, y, s=55, color=renk, edgecolors="white", linewidths=1.2,
                       zorder=3, marker="<" if r < ALT_SINIR else "o")
    ax.set_title(ad)
    ax.set_xlim(ALT_SINIR - 0.15, 1)
    ax.set_xlabel("Kritiklik puanı r")
    ax.text(ALT_SINIR - 0.1, len(satirlar) - 0.45, "başarısız", color="#a11d1e",
            fontsize=9, va="top")
    for k in ("top", "right", "left"):
        ax.spines[k].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(
        lambda v, _: ("≤ −1" if v <= ALT_SINIR else f"{v:g}").replace(".", ",").replace("-", "−")))

eksenler[0].set_yticks(range(len(satirlar)), [OLAYLAR[o] for o in satirlar])
for talep, renk in TALEP_RENK.items():
    eksenler[1].scatter([], [], s=55, color=renk, label=f"{talep} araç/saat")
eksenler[1].scatter([], [], s=55, color="#8a8a8a", marker="<", label="r < −1 (kırpıldı)")
fig.legend(loc="outside lower center", ncol=4, frameon=False, title="Ana yol talebi")

SEKIL.mkdir(exist_ok=True)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"olay_testi.{u}", dpi=300)
print("Kaydedildi:", SEKIL / "olay_testi.png")
