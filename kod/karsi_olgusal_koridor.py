"""
Deney 08: Koridorda karsi-olgusal analiz (Formdaki Adim 7)

Deney 07'de arama yontemlerinin buldugu basarisiz senaryolar arasindan
birbirinden farkli SENARYO_SAYISI tanesi secilir. Her senaryoda alti degiskenin
her biri tek tek (digerleri sabit) "guvenli" yone degistirilir ve basarisizligi
ortadan kaldiran EN KUCUK degisiklik bulunur (tarama + ikili arama, Deney 04 ile
ayni yontem).

Degisiklikler, degiskenin arama araligina gore YUZDE olarak da verilir; boylece
farkli birimlerdeki degiskenler (arac/saat, sn, m, oran) karsilastirilabilir:
kucuk yuzde = sistem o degiskene cok duyarli.

Basarisizlik olcutu: dolayli etki (Deney 07 ile ayni).
"""

from arama_koridor import degerlendir, UZAY, DEGISKENLER, ALT, UST, birime  # libsumo once

import csv
import os
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
KAYNAK = PROJE / "deneyler" / "07_koridor_arama" / "degerlendirmeler.csv"
KLASOR = PROJE / "deneyler" / "08_koridor_karsi_olgusal"
SONUC_CSV = KLASOR / "sonuclar.csv"
DENEME_CSV = KLASOR / "denemeler.csv"
SENARYOLAR_CSV = KLASOR / "secilen_senaryolar.csv"

SENARYO_SAYISI = 8
# Cok derin basarisizliklar tek bir degiskenle duzeltilemeyebilir; analiz icin
# sinira yakin (KRITIKLIK_ALT <= r < 0) basarisiz senaryolar tercih edilir.
KRITIKLIK_ALT = -1.0
SONUC_ALANLARI = ["senaryo", "degisken", "baslangic", "guvenli_uc", "durum", "sinir",
                  "gereken_degisim", "aralik_yuzdesi", "simulasyon"]
TARAMA_NOKTASI = 4
# Her degisken icin guvenli uc (degisken bu yone degistirilir) ve hassasiyet
GUVENLI_UC = {"ana_talep": UZAY["ana_talep"][0], "yan_talep": UZAY["yan_talep"][0],
              "sol_oran": 0.0, "kaza_suresi": 0, "kaza_konumu": UZAY["kaza_konumu"][1],
              "tikama_orani": 0.0}
HASSASIYET = {"ana_talep": 10, "yan_talep": 10, "sol_oran": 0.01,
              "kaza_suresi": 15, "kaza_konumu": 5, "tikama_orani": 0.02}


def senaryo_sec():
    """Deney 07'deki basarisiz senaryolardan birbirinden en uzak olanlari secer."""
    d = pd.read_csv(KAYNAK)
    d = d[d["basarisiz"]].drop_duplicates(subset=DEGISKENLER)
    yakin = d[d["kritiklik"] >= KRITIKLIK_ALT]
    if len(yakin) >= SENARYO_SAYISI:
        d = yakin
    d = d.reset_index(drop=True)
    X = birime(d[DEGISKENLER].values)
    secilen = [int(np.argmax(d["kritiklik"].values))]   # sinira en yakin senaryodan basla
    while len(secilen) < min(SENARYO_SAYISI, len(d)):
        uzaklik = np.min(((X[:, None, :] - X[secilen][None, :, :]) ** 2).sum(-1), axis=1)
        secilen.append(int(np.argmax(uzaklik)))           # secilenlere en uzak olan
    s = d.loc[secilen, DEGISKENLER + ["kritiklik", "yontem", "tekrar"]].reset_index(drop=True)
    s.insert(0, "senaryo", [f"S{i + 1}" for i in range(len(s))])
    return s


def karsi_olgusal(arg):
    senaryo, x0, degisken = arg
    i = DEGISKENLER.index(degisken)
    baslangic, uc, hassas = x0[i], GUVENLI_UC[degisken], HASSASIYET[degisken]
    denemeler = []

    def dene(deger):
        x = list(x0)
        x[i] = deger
        s = degerlendir(x)
        denemeler.append({"senaryo": senaryo, "degisken": degisken,
                          "deger": round(float(deger), 3),
                          "kritiklik": s["kritiklik"], "basarisiz": s["basarisiz"]})
        return s["basarisiz"]

    sonuc = {"senaryo": senaryo, "degisken": degisken, "baslangic": round(baslangic, 3),
             "guvenli_uc": uc}
    if abs(baslangic - uc) <= hassas:
        sonuc.update(durum="zaten_guvenli_ucta")
    else:
        yol = np.linspace(baslangic, uc, TARAMA_NOKTASI + 2)
        durumlar = [dene(v) for v in yol]
        if not durumlar[0]:
            sonuc.update(durum="baslangic_basarisiz_degil")
        elif all(durumlar):
            sonuc.update(durum="bu_degiskenle_duzeltilemez")
        else:
            degisim = sum(durumlar[k] != durumlar[k + 1] for k in range(len(durumlar) - 1))
            ilk_guvenli = durumlar.index(False)
            if degisim == 1:
                kotu, iyi = yol[ilk_guvenli - 1], yol[ilk_guvenli]
                while abs(kotu - iyi) > hassas:
                    orta = (kotu + iyi) / 2
                    if dene(orta):
                        kotu = orta
                    else:
                        iyi = orta
                sinir, durum = iyi, "monoton_ikili_arama"
            else:
                sinir, durum = yol[ilk_guvenli], "monoton_degil_tarama"
            aralik = UST[i] - ALT[i]
            sonuc.update(durum=durum, sinir=round(float(sinir), 3),
                         gereken_degisim=round(float(sinir - baslangic), 3),
                         aralik_yuzdesi=round(float(100 * abs(sinir - baslangic) / aralik), 1))
    sonuc["simulasyon"] = len(denemeler) * 5
    return sonuc, denemeler


def ekle(dosya, satirlar, alanlar=None):
    if not satirlar:
        return
    yeni = not dosya.exists()
    with open(dosya, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar or list(satirlar[0].keys()), restval="")
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    for f in (SONUC_CSV, DENEME_CSV):
        if f.exists():
            f.unlink()          # her calistirmada bastan
    secilen = senaryo_sec()
    secilen.to_csv(SENARYOLAR_CSV, index=False)
    print("Secilen basarisiz senaryolar:")
    print(secilen.to_string(index=False))

    gorevler = [(r["senaryo"], [float(r[k]) for k in DEGISKENLER], d)
                for _, r in secilen.iterrows() for d in DEGISKENLER]
    # Uzun surecek gorevler (yuksek talep, uzun kaza) once baslasin
    gorevler.sort(key=lambda g: -(g[1][0] + g[1][3]))
    print(f"\n{len(gorevler)} analiz (senaryo x degisken) basliyor...")
    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    basla = time.time()
    with Pool(min(cekirdek, len(gorevler))) as havuz:
        for n, (sonuc, denemeler) in enumerate(havuz.imap_unordered(karsi_olgusal, gorevler), 1):
            ekle(SONUC_CSV, [sonuc], SONUC_ALANLARI)
            ekle(DENEME_CSV, denemeler)
            if "sinir" in sonuc:
                ek = (f"{sonuc['baslangic']} -> {sonuc['sinir']} "
                      f"(araligin %{sonuc['aralik_yuzdesi']}'i)")
            else:
                ek = sonuc["durum"]
            kalan = (time.time() - basla) / n * (len(gorevler) - n)
            print(f"[{n}/{len(gorevler)}] {sonuc['senaryo']} {sonuc['degisken']:12s} {ek} "
                  f"| kalan ~{kalan/60:.1f} dk")
    print("Bitti. Sonuclar:", KLASOR)
