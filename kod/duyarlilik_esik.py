"""
Duyarlilik analizi 1: Basarisizlik esikleri

Kritiklik puanindaki esikler (gecikme 80 sn, bekleme 2*C = 180 sn) degistirilirse
ana bulgular korunuyor mu? Simulasyon GEREKMEZ: her kosunun gecikme, kuyruk ve
bekleme degerleri CSV'lerde kayitli oldugu icin, basarisizlik yeni esiklerle
yeniden hesaplanir.

Incelenen bulgular:
  B1  (Deney 02) Adaptif kontrol basarisizlik sinirini ileri itiyor
  B15 (Deney 06) Adaptif kontrolun ustunlugu kaza uzadikca kayboluyor (dolayli etki)
"""

from itertools import product
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
D02 = PROJE / "deneyler" / "02_izgara_tarama" / "kosular.csv"
D06 = PROJE / "deneyler" / "06_koridor_harita" / "kosular.csv"
KLASOR = PROJE / "deneyler" / "09_duyarlilik_esik"
SEKIL = PROJE / "sekiller"

DEVIR = 90
GECIKME_ESIKLERI = [60, 80, 100]                          # sn/arac
BEKLEME_ESIKLERI = [1.5 * DEVIR, 2 * DEVIR, 3 * DEVIR]   # 135, 180, 270 sn
TEMEL = (80, 2 * DEVIR)
ADLAR = {"sabit": "Sabit zamanlı", "aracalgilamali": "Araç algılamalı",
         "gecikme": "Gecikme temelli"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def basarisizlik(k, esik_d, esik_w, ek=""):
    """Her kosu icin yeni esiklerle kritiklik ve basarisizlik."""
    r = np.minimum.reduce([1 - k[f"gecikme{ek}"] / esik_d,
                           1 - k[f"max_kuyruk{ek}"] / k["kuyruk_esigi"],
                           1 - k[f"max_bekleme{ek}"] / esik_w])
    return r < 0


def senaryo_karari(k, anahtarlar, esik_d, esik_w, ek=""):
    """Seed'lerin en az yarisi basarisizsa senaryo basarisiz."""
    k = k.assign(b=basarisizlik(k, esik_d, esik_w, ek))
    return k.groupby(anahtarlar)["b"].mean().ge(0.5).rename("basarisiz").reset_index()


def dayanilan_talep(s, grup):
    """Her grup icin: talep artarken ilk basarisizliktan onceki en yuksek talep."""
    sonuc = {}
    for anahtar, g in s.groupby(grup):
        g = g.sort_values("ana_talep")
        basarisiz = g[g["basarisiz"]]["ana_talep"]
        ilk = basarisiz.min() if len(basarisiz) else np.inf
        guvenli = g[g["ana_talep"] < ilk]["ana_talep"]
        sonuc[anahtar] = guvenli.max() if len(guvenli) else np.nan
    return pd.Series(sonuc)


satirlar_02, satirlar_06, degisen = [], [], []

# ---------------- Deney 02: tek kavsak ----------------
k02 = pd.read_csv(D02)
temel02 = senaryo_karari(k02, ["kontrol", "sol_oran", "ana_talep"], *TEMEL)
for esik_d, esik_w in product(GECIKME_ESIKLERI, BEKLEME_ESIKLERI):
    s = senaryo_karari(k02, ["kontrol", "sol_oran", "ana_talep"], esik_d, esik_w)
    degisen.append({"deney": "02", "esik_gecikme": esik_d, "esik_bekleme": esik_w,
                    "karari_degisen_senaryo_%": round(
                        100 * (s["basarisiz"] != temel02["basarisiz"]).mean(), 1)})
    s = s[(s["sol_oran"] >= 0.05) & (s["sol_oran"] <= 0.30)]   # sinirin net oldugu satirlar
    d = {kod: dayanilan_talep(s[s.kontrol == kod], "sol_oran") for kod in ADLAR}
    ustunluk = 100 * (d["aracalgilamali"] / d["sabit"] - 1)
    satirlar_02.append({"esik_gecikme": esik_d, "esik_bekleme": esik_w,
                        **{f"sinir_{kod}": round(d[kod].mean()) for kod in ADLAR},
                        "adaptif_ustunlugu_%": round(ustunluk.mean(), 1)})

# ---------------- Deney 06: koridor (dolayli etki, tikama 0) ----------------
if D06.exists():
    k06 = pd.read_csv(D06)
    k06 = k06[np.isclose(k06["tikama_orani"], 0)]
    anahtar = ["kontrol", "kaza_suresi", "ana_talep"]
    temel06 = senaryo_karari(k06, anahtar, *TEMEL, ek="_dolayli")
    for esik_d, esik_w in product(GECIKME_ESIKLERI, BEKLEME_ESIKLERI):
        s = senaryo_karari(k06, anahtar, esik_d, esik_w, ek="_dolayli")
        degisen.append({"deney": "06", "esik_gecikme": esik_d, "esik_bekleme": esik_w,
                        "karari_degisen_senaryo_%": round(
                            100 * (s["basarisiz"] != temel06["basarisiz"]).mean(), 1)})
        d = {kod: dayanilan_talep(s[s.kontrol == kod], "kaza_suresi") for kod in ADLAR}
        for kaza in sorted(s["kaza_suresi"].unique()):
            sb, ad = d["sabit"].get(kaza, np.nan), d["aracalgilamali"].get(kaza, np.nan)
            satirlar_06.append({"esik_gecikme": esik_d, "esik_bekleme": esik_w,
                                "kaza_dk": kaza / 60, "sinir_sabit": sb, "sinir_aracalgilamali": ad,
                                "adaptif_ustunlugu_%": round(100 * (ad / sb - 1), 1)
                                if sb and sb == sb and ad == ad else np.nan})

KLASOR.mkdir(parents=True, exist_ok=True)
t02, t06, td = pd.DataFrame(satirlar_02), pd.DataFrame(satirlar_06), pd.DataFrame(degisen)
t02.to_csv(KLASOR / "deney02_sinirlar.csv", index=False)
td.to_csv(KLASOR / "karari_degisen.csv", index=False)
pd.set_option("display.width", 160)
print("=== Deney 02 (tek kavsak): dayanilan en yuksek talep (sol %5-%30 ortalamasi) ===")
print(t02.to_string(index=False))

# ---------------- Grafik ----------------
SEKIL.mkdir(exist_ok=True)
ncol = 2 if len(t06) else 1
fig, eksenler = plt.subplots(1, ncol, figsize=(6 * ncol, 4), constrained_layout=True,
                             squeeze=False)
ax = eksenler[0, 0]
etiketler = [f"{d:.0f} / {w:.0f}" for d, w in zip(t02.esik_gecikme, t02.esik_bekleme)]
temel_i = [i for i, (d, w) in enumerate(zip(t02.esik_gecikme, t02.esik_bekleme)) if (d, w) == TEMEL]
renk = ["#ec4647" if i in temel_i else "#9ec5f4" for i in range(len(t02))]
ax.bar(range(len(t02)), t02["adaptif_ustunlugu_%"], color=renk, width=0.7)
ax.set_xticks(range(len(t02)), etiketler, rotation=45, ha="right")
ax.set_xlabel("Eşikler: gecikme (sn) / bekleme (sn)")
ax.set_ylabel("Araç algılamalının üstünlüğü (%)")
ax.set_title("Tek kavşak: adaptif kontrolün sınırı ileri itmesi", fontsize=10)
ax.grid(axis="y", color="#e5e5e5")
for k in ("top", "right"):
    ax.spines[k].set_visible(False)

if len(t06):
    t06.to_csv(KLASOR / "deney06_sinirlar.csv", index=False)
    print("\n=== Deney 06 (koridor, dolayli etki): adaptif ustunlugu (%) ===")
    print(t06.pivot_table(index=["esik_gecikme", "esik_bekleme"], columns="kaza_dk",
                          values="adaptif_ustunlugu_%").to_string())
    ax = eksenler[0, 1]
    for (d, w), g in t06.groupby(["esik_gecikme", "esik_bekleme"]):
        temel = (d, w) == TEMEL
        ax.plot(g["kaza_dk"], g["adaptif_ustunlugu_%"], marker="o", ms=4,
                color="#ec4647" if temel else "#9ec5f4", lw=2.5 if temel else 1,
                zorder=3 if temel else 2, label="Temel eşikler (80 / 180)" if temel else None)
    ax.plot([], [], color="#9ec5f4", lw=1, label="Diğer 8 eşik bileşimi")
    ax.set_xlabel("Kaza süresi (dk)")
    ax.set_ylabel("Araç algılamalının üstünlüğü (%)")
    ax.set_title("Koridor: kaza uzadıkça üstünlüğün azalması", fontsize=10)
    ax.grid(axis="y", color="#e5e5e5")
    ax.legend(frameon=False)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)

for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"duyarlilik_esik.{u}", dpi=300)
print("\n=== Esikler degisince karari degisen senaryo orani ===")
print(td.to_string(index=False))
print("\nKaydedildi:", KLASOR, "ve", SEKIL / "duyarlilik_esik.png")
