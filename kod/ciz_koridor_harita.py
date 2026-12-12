"""
Deney 06 grafikleri: koridorda talep x kaza suresi haritalari

Ust satir: surucu davranisi "kurallara uyan" (tikama 0)
Alt satir: suruculerin %30'u kavsagi tikiyor (tikama 0.3)
Sutunlar: uc kontrol yontemi

(a) koridor_harita_kritiklik         : tum araclar (formdaki tanim)
(b) koridor_harita_kritiklik_dolayli : kazanin kapattigi yolu kullanmayan araclar,
                                       yani kazanin aga yayilan dolayli etkisi
(c) koridor_harita_tasma              : komsu kavsaga tasma suresi (dk),
                                       kesikli cizgi = tasmanin 1 dakikayi astigi sinir
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

PROJE = Path(__file__).resolve().parent.parent
OZET = PROJE / "deneyler" / "06_koridor_harita" / "ozet.csv"
SEKIL = PROJE / "sekiller"

KONTROLLER = {"sabit": "Sabit zamanlı", "aracalgilamali": "Araç algılamalı",
              "gecikme": "Gecikme temelli"}
TIKAMALAR = {0.0: "Kurallara uyan sürücüler", 0.3: "Sürücülerin %30'u kavşağı tıkıyor"}
KRITIK_RENK = LinearSegmentedColormap.from_list(
    "kritiklik", ["#a11d1e", "#ec4647", "#efefef", "#257de0", "#174a87"])
TASMA_RENK = LinearSegmentedColormap.from_list(
    "tasma", ["#f7f7f7", "#f6c7a7", "#e8803a", "#a44a0e", "#5a2504"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

d = pd.read_csv(OZET)
d["kaza_dk"] = d["kaza_suresi"] / 60
d["tasma_dk"] = d["ort_tasma_suresi"] / 60


def harita(deger, renk, norm, cizgi, cizgi_stili, cb_etiket, dosya_adi, cb_ayar=None):
    fig, eksenler = plt.subplots(2, 3, figsize=(13, 7.2), sharex=True, sharey=True,
                                 constrained_layout=True)
    for i, (tik, satir_ad) in enumerate(TIKAMALAR.items()):
        for j, (kod, ad) in enumerate(KONTROLLER.items()):
            ax = eksenler[i, j]
            t = (d[(d.kontrol == kod) & np.isclose(d.tikama_orani, tik)]
                 .pivot(index="kaza_dk", columns="ana_talep", values=deger).sort_index())
            im = ax.pcolormesh(t.columns, range(len(t.index)), t.values, cmap=renk,
                               norm=norm, shading="nearest", edgecolors="white", linewidth=0.5)
            if np.nanmin(t.values) < cizgi < np.nanmax(t.values):
                ax.contour(t.columns, range(len(t.index)), t.values, levels=[cizgi],
                           colors="black", linewidths=2, linestyles=cizgi_stili)
            ax.set_yticks(range(len(t.index)),
                          [f"{v:g}".replace(".", ",") for v in t.index])
            if i == 0:
                ax.set_title(ad)
            if i == 1:
                ax.set_xlabel("Ana yol talebi (araç/saat/yön)")
            if j == 0:
                ax.set_ylabel(f"{satir_ad}\n\nKaza süresi (dk)")
            for k in ("top", "right"):
                ax.spines[k].set_visible(False)
    cb = fig.colorbar(im, ax=eksenler, shrink=0.85)
    cb.set_label(cb_etiket)
    if cb_ayar:
        cb_ayar(cb)
    SEKIL.mkdir(exist_ok=True)
    for u in ("png", "pdf"):
        fig.savefig(SEKIL / f"{dosya_adi}.{u}", dpi=300)
    print("Kaydedildi:", SEKIL / f"{dosya_adi}.png")


d["r"] = d["ort_kritiklik"].clip(-1, 1)
d["r_dolayli"] = d["ort_kritiklik_dolayli"].clip(-1, 1)


def kritik_cb(cb):
    cb.set_ticks([-1, -0.5, 0, 0.5, 1])
    cb.ax.set_yticklabels(["≤ −1", "−0,5", "0", "0,5", "1"])


harita("r", KRITIK_RENK, TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1), 0, "solid",
       "Kritiklik puanı r  (r < 0: başarısız)", "koridor_harita_kritiklik", kritik_cb)
harita("r_dolayli", KRITIK_RENK, TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1), 0, "solid",
       "Kritiklik puanı r (kaza yolunu kullanmayan araçlar)",
       "koridor_harita_kritiklik_dolayli", kritik_cb)
harita("tasma_dk", TASMA_RENK, plt.Normalize(0, max(1, d["tasma_dk"].max())), 1, "dashed",
       "Komşu kavşağa taşma süresi (dk)", "koridor_harita_tasma")
