"""
Deney 08 grafigi: hangi degisken basarisizligi en kolay ortadan kaldiriyor?

Satirlar: secilen basarisiz senaryolar. Sutunlar: alti degisken.
Hucredeki sayi: basarisizligi kaldirmak icin gereken degisiklik, degiskenin
arama araliginin yuzdesi olarak. Kucuk sayi (koyu renk) = sistem o degiskene
cok duyarli. "x" = o degiskeni tek basina degistirmek yetmiyor.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "08_koridor_karsi_olgusal"
SEKIL = PROJE / "sekiller"

ADLAR = {"ana_talep": "Ana yol\ntalebi ↓", "yan_talep": "Yan yol\ntalebi ↓",
         "sol_oran": "Sola dönüş\noranı ↓", "kaza_suresi": "Kaza\nsüresi ↓",
         "kaza_konumu": "Kazanın\nuzaklığı ↑", "tikama_orani": "Tıkayan\nsürücü ↓"}
RENK = LinearSegmentedColormap.from_list("duyarlilik", ["#174a87", "#257de0", "#9ec5f4", "#eef4fc"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

s = pd.read_csv(KLASOR / "sonuclar.csv")
sec = pd.read_csv(KLASOR / "secilen_senaryolar.csv")
senaryolar = list(sec["senaryo"])
tablo = s.pivot(index="senaryo", columns="degisken", values="aralik_yuzdesi") \
         .reindex(index=senaryolar, columns=list(ADLAR))
durum = s.pivot(index="senaryo", columns="degisken", values="durum") \
         .reindex(index=senaryolar, columns=list(ADLAR))

fig, ax = plt.subplots(figsize=(9.5, 0.55 * len(senaryolar) + 1.8), constrained_layout=True)
im = ax.imshow(tablo.values.astype(float), cmap=RENK, vmin=0, vmax=100, aspect="auto")
for i in range(tablo.shape[0]):
    for j in range(tablo.shape[1]):
        v = tablo.values[i, j]
        if np.isnan(v):
            etiket = "–" if durum.values[i, j] == "zaten_guvenli_ucta" else "×"
            ax.text(j, i, etiket, ha="center", va="center", color="#8a8a8a", fontsize=13)
        else:
            ax.text(j, i, f"%{v:.0f}", ha="center", va="center", fontsize=9,
                    color="white" if v < 35 else "#1d1d1d")
ax.set_xticks(range(len(ADLAR)), list(ADLAR.values()))
etiketler = [f"{r.senaryo}  ({r.ana_talep:.0f} araç/sa, kaza {r.kaza_suresi / 60:.1f} dk, "
             f"{r.kaza_konumu:.0f} m)".replace(".", ",") for r in sec.itertuples()]
ax.set_yticks(range(len(senaryolar)), etiketler)
ax.tick_params(length=0)
for k in ax.spines.values():
    k.set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.8)
cb.set_label("Gereken değişiklik (aralığın %'si)")
SEKIL.mkdir(exist_ok=True)
for u in ("png", "pdf"):
    fig.savefig(SEKIL / f"karsi_olgusal_koridor.{u}", dpi=300)

# Ozet: her degisken icin kac senaryoyu duzeltebiliyor, ortanca degisiklik ne kadar
ozet = s.groupby("degisken").agg(
    duzeltebildigi=("aralik_yuzdesi", lambda x: int(x.notna().sum())),
    ortanca_degisim_yuzde=("aralik_yuzdesi", "median")).reindex(list(ADLAR))
# Her senaryoda en kucuk degisiklikle duzelten degisken (hic duzeltilemeyen senaryolar atlanir)
en_etkili = tablo.dropna(how="all").astype(float).idxmin(axis=1)
ozet["en_etkili_oldugu_senaryo"] = en_etkili.value_counts().reindex(list(ADLAR)).fillna(0).astype(int)
ozet["hicbir_degiskenle_duzelmeyen_senaryo"] = int(tablo.isna().all(axis=1).sum())
ozet.to_csv(KLASOR / "degisken_ozeti.csv")
print(ozet.to_string())
print("Kaydedildi:", SEKIL / "karsi_olgusal_koridor.png")
