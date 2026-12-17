"""
Sayi kontrolu: bulgular.md'deki haritalardan okunmus sayilari CSV'lerden hesaplar.

SADECE OKUR: hicbir dosyayi degistirmez ve yeni dosya olusturmaz.
Hesaplanan degerleri yalnizca ekrana yazar.

"Dayanilan talep": talep artarken ilk basarisizliktan onceki en yuksek talep
(izgara adimi 100 arac/saat oldugu icin gercek sinir bu deger ile bir sonraki
adim arasindadir; ikisi birlikte yazilir).
"""

from pathlib import Path

import numpy as np
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
D02 = PROJE / "deneyler" / "02_izgara_tarama"
D06 = PROJE / "deneyler" / "06_koridor_harita"
ADLAR = {"sabit": "Sabit zamanli", "aracalgilamali": "Arac algilamali",
         "gecikme": "Gecikme temelli"}
satirlar = []


def yaz(metin=""):
    print(metin)
    satirlar.append(metin)


def sinir(g, sutun="basarisiz", eksen="ana_talep"):
    """(son guvenli deger, ilk basarisiz deger) - eksen boyunca artarken."""
    g = g.sort_values(eksen)
    bas = g[g[sutun].astype(bool)][eksen]
    ilk = bas.min() if len(bas) else None
    guv = g[g[eksen] < ilk][eksen] if ilk is not None else g[eksen]
    son = guv.max() if len(guv) else None
    return son, ilk


def aralik(son, ilk, birim=""):
    if ilk is None:
        return f"hic basarisiz olmuyor (en yuksek denenen: {son}{birim})"
    if son is None:
        return f"en dusuk degerde bile basarisiz ({ilk}{birim})"
    return f"{son}{birim} guvenli, {ilk}{birim} basarisiz"


# ===================== Deney 02: tek kavsak =====================
o2 = pd.read_csv(D02 / "ozet.csv")
k2 = pd.read_csv(D02 / "kosular.csv")
yaz("=" * 70)
yaz("DENEY 02 (tek kavsak)")
yaz("=" * 70)

yaz("\nB1 / B2 - Her sola donus oraninda sinir (ana yol talebi, arac/saat/yon):")
for sol in sorted(o2["sol_oran"].unique()):
    parca = [f"sol={sol:.2f}:"]
    for kod in ADLAR:
        son, ilk = sinir(o2[(o2.kontrol == kod) & np.isclose(o2.sol_oran, sol)])
        parca.append(f"{kod}: {aralik(son, ilk)}")
    yaz("  " + " | ".join(parca))

yaz("\nB1 - Sola donus %20'de adaptif ustunlugu (son guvenli talebe gore):")
s = {kod: sinir(o2[(o2.kontrol == kod) & np.isclose(o2.sol_oran, 0.20)])[0] for kod in ADLAR}
for kod in ["aracalgilamali", "gecikme"]:
    if s["sabit"] and s[kod]:
        yaz(f"  {kod}: {s[kod]} / sabit {s['sabit']} -> +%{100 * (s[kod] / s['sabit'] - 1):.0f}")

yaz("\nB2 - Sola donus %0 iken basarisiz senaryo var mi?")
sifir = o2[np.isclose(o2.sol_oran, 0)]
for kod in ADLAR:
    yaz(f"  {kod}: {int(sifir[sifir.kontrol == kod]['basarisiz'].sum())} basarisiz senaryo "
        f"(en yuksek talep {sifir['ana_talep'].max()})")

yaz("\nB3 - Basarisiz kosularda neden dagilimi:")
yaz("  " + k2[k2.basarisiz.astype(bool)].groupby(["kontrol", "neden"]).size()
    .to_string().replace("\n", "\n  "))

# ===================== Deney 06: koridor =====================
if (D06 / "ozet.csv").exists():
    o6 = pd.read_csv(D06 / "ozet.csv")
    o6["kaza_dk"] = o6["kaza_suresi"] / 60
    yaz("\n" + "=" * 70)
    yaz("DENEY 06 (koridor, kaza B cikisinda, yol tamamen kapali)")
    yaz("=" * 70)

    yaz("\nB9 / B10 - Komsu kavsaga tasmanin 1 dakikayi astigi en kisa kaza suresi (dk):")
    for tik in sorted(o6["tikama_orani"].unique()):
        yaz(f"  tikama orani {tik}:")
        for kod in ADLAR:
            parca = []
            for ana in sorted(o6["ana_talep"].unique()):
                g = o6[(o6.kontrol == kod) & np.isclose(o6.tikama_orani, tik) & (o6.ana_talep == ana)]
                t = g[g["ort_tasma_suresi"] >= 60]["kaza_dk"]
                parca.append(f"{ana}:{t.min():g}" if len(t) else f"{ana}:-")
            yaz(f"    {kod:15s} " + "  ".join(parca))
    yaz("  ('-' = denenen en uzun kazada bile 1 dk'yi asmiyor)")

    yaz("\nB11 - Arac algilamali, 15 dk kaza: ortalama gecikme (tum taleplerin ortalamasi):")
    for tik in sorted(o6["tikama_orani"].unique()):
        g = o6[(o6.kontrol == "aracalgilamali") & (o6.kaza_suresi == 900) & np.isclose(o6.tikama_orani, tik)]
        if len(g):
            yaz(f"  tikama {tik}: {g['ort_gecikme'].mean():.1f} sn")

    yaz("\nB13 - 400 arac/saat, 4 dk kaza, arac algilamali, tikama 0:")
    g = o6[(o6.kontrol == "aracalgilamali") & (o6.ana_talep == 400) & (o6.kaza_suresi == 240)
           & np.isclose(o6.tikama_orani, 0)]
    if len(g):
        r = g.iloc[0]
        yaz(f"  tum araclar: r = {r['ort_kritiklik']}, basarisiz = {r['basarisiz']}")
        yaz(f"  dolayli etki: r = {r['ort_kritiklik_dolayli']}, basarisiz = {r['basarisiz_dolayli']}")

    yaz("\nB16 - Dolayli basarisizlik ile tasmanin basladigi kaza suresi (arac algilamali, tikama 0):")
    for ana in sorted(o6["ana_talep"].unique()):
        g = o6[(o6.kontrol == "aracalgilamali") & (o6.ana_talep == ana) & np.isclose(o6.tikama_orani, 0)]
        son, ilk = sinir(g, "basarisiz_dolayli", "kaza_dk")
        t = g[g["ort_tasma_suresi"] >= 60]["kaza_dk"]
        yaz(f"  {ana}: dolayli basarisizlik -> {aralik(son, ilk, ' dk')} | "
            f"tasma >= 1 dk ilk kez: {t.min():g} dk" if len(t) else
            f"  {ana}: dolayli basarisizlik -> {aralik(son, ilk, ' dk')} | tasma >= 1 dk: yok")

    yaz("\nB17 - Dolayli basarisizligin basladigi kaza suresi, tikama 0 ve 0.3:")
    for kod in ADLAR:
        parca = []
        for ana in sorted(o6["ana_talep"].unique()):
            iki = []
            for tik in sorted(o6["tikama_orani"].unique()):
                g = o6[(o6.kontrol == kod) & (o6.ana_talep == ana) & np.isclose(o6.tikama_orani, tik)]
                iki.append(sinir(g, "basarisiz_dolayli", "kaza_dk")[1])
            parca.append(f"{ana}:" + "/".join("-" if v is None else f"{v:g}" for v in iki))
        yaz(f"  {kod:15s} " + "  ".join(parca))
    yaz("  (talep: ilk basarisiz kaza suresi dk, tikama 0 / tikama 0.3; '-' = hic basarisiz degil)")
