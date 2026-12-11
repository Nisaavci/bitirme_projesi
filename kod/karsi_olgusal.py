"""
Deney 04: Karsi-olgusal analiz (Formdaki Adim 7)

Basarisiz bir senaryoda tek bir degiskeni degistirip digerlerini sabit tutarak
"bu degisken ne kadar farkli olsaydi sistem basarisiz olmazdi?" sorusunu
cevaplar. Basarisizligi ortadan kaldiran EN KUCUK degisikligi bulur.

Yontem:
 1. Tarama: Senaryodan guvenli uca dogru birkac esit aralikli nokta denenir.
    Basarisizlik durumu bu yol boyunca tek bir kez degisiyorsa (monoton),
 2. Ikili arama: degisimin oldugu aralik, istenen hassasiyete kadar ikiye bolunur.
    Monoton degilse, taramada bulunan ilk guvenli nokta raporlanir.

Dogrulama: Senaryolar izgara noktalarindan secildigi icin, bulunan sinir
Deney 02 haritasinin gosterdigi aralikla karsilastirilabilir.
"""

from simulasyon import senaryo_degerlendir   # libsumo once yuklensin

import csv
import os
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "04_karsi_olgusal"
SONUC_CSV = KLASOR / "sonuclar.csv"
DENEME_CSV = KLASOR / "denemeler.csv"
IZGARA = PROJE / "deneyler" / "02_izgara_tarama" / "ozet.csv"

KONTROL = "aracalgilamali"
SEEDLER = (1, 2, 3, 4, 5)
YAN_KATSAYI = 0.4
SAG_ORAN = 0.10

# Incelenecek basarisiz senaryolar (izgara noktalari, dogrulama icin)
SENARYOLAR = [(1100, 0.30), (1000, 0.20), (1200, 0.10), (900, 0.35)]

# Her degisken icin: guvenli uc (degisken buraya kadar azaltilabilir) ve hassasiyet
DEGISKENLER = {
    "ana_talep": {"guvenli_uc": 300, "hassasiyet": 10},
    "sol_oran": {"guvenli_uc": 0.0, "hassasiyet": 0.01},
}
TARAMA_NOKTASI = 4      # monotonluk kontrolu icin ara nokta sayisi


def calistir_senaryo(ana, sol):
    ana = int(round(ana))
    sol = round(float(sol), 3)
    ozet, _ = senaryo_degerlendir(ana, round(ana * YAN_KATSAYI), sol, SAG_ORAN,
                                  KONTROL, SEEDLER)
    return ozet


def karsi_olgusal(arg):
    ana0, sol0, degisken = arg
    ayar = DEGISKENLER[degisken]
    denemeler = []

    def dene(deger):
        ana, sol = (deger, sol0) if degisken == "ana_talep" else (ana0, deger)
        o = calistir_senaryo(ana, sol)
        denemeler.append({"ana0": ana0, "sol0": sol0, "degisken": degisken,
                          "deger": round(deger, 3), "kritiklik": o["ort_kritiklik"],
                          "basarisiz_oran": o["basarisiz_oran"],
                          "basarisiz": o["basarisiz"]})
        return o["basarisiz"]

    baslangic = ana0 if degisken == "ana_talep" else sol0
    uc = ayar["guvenli_uc"]

    # 1) Tarama: baslangictan guvenli uca dogru
    yol = np.linspace(baslangic, uc, TARAMA_NOKTASI + 2)
    durumlar = [dene(v) for v in yol]

    sonuc = {"ana0": ana0, "sol0": sol0, "degisken": degisken, "baslangic": baslangic}
    if not durumlar[0]:
        sonuc.update(durum="baslangic_basarisiz_degil")
    elif all(durumlar):
        sonuc.update(durum="bu_degiskenle_duzeltilemez")
    else:
        degisim = sum(durumlar[i] != durumlar[i + 1] for i in range(len(durumlar) - 1))
        ilk_guvenli = durumlar.index(False)
        if degisim == 1:
            # 2) Ikili arama: [basarisiz, guvenli] araligini daralt
            kotu, iyi = yol[ilk_guvenli - 1], yol[ilk_guvenli]
            while abs(kotu - iyi) > ayar["hassasiyet"]:
                orta = (kotu + iyi) / 2
                if dene(orta):
                    kotu = orta
                else:
                    iyi = orta
            sinir, durum = iyi, "monoton_ikili_arama"
        else:
            sinir, durum = yol[ilk_guvenli], "monoton_degil_tarama"
        if degisken == "ana_talep":
            sinir = int(round(sinir))       # arac sayisi tam sayi olsun
        degisim_miktari = baslangic - sinir
        sonuc.update(durum=durum, sinir=round(sinir, 3),
                     gereken_degisim=round(degisim_miktari, 3),
                     yuzde_degisim=round(100 * degisim_miktari / baslangic, 1))
    sonuc["simulasyon"] = len(denemeler) * len(SEEDLER)
    return sonuc, denemeler


def izgara_araligi(ana0, sol0, degisken):
    """Deney 02 haritasina gore gercek sinirin bulundugu aralik."""
    g = pd.read_csv(IZGARA)
    g = g[g["kontrol"] == KONTROL]
    if degisken == "ana_talep":
        satir = g[np.isclose(g["sol_oran"], sol0)].sort_values("ana_talep")
        x, y = satir["ana_talep"].values, satir["basarisiz"].values
    else:
        satir = g[g["ana_talep"] == ana0].sort_values("sol_oran")
        x, y = satir["sol_oran"].values, satir["basarisiz"].values
    for i in range(len(x) - 1):
        if not y[i] and y[i + 1]:
            return x[i], x[i + 1]
    return None, None


def ekle(dosya, satirlar):
    if not satirlar:
        return
    yeni = not dosya.exists()
    with open(dosya, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    for f in (SONUC_CSV, DENEME_CSV):
        if f.exists():
            f.unlink()          # her calistirmada bastan
    gorevler = [(a, s, d) for a, s in SENARYOLAR for d in DEGISKENLER]
    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    with Pool(min(cekirdek, len(gorevler))) as havuz:
        for sonuc, denemeler in havuz.imap_unordered(karsi_olgusal, gorevler):
            alt, ust = izgara_araligi(sonuc["ana0"], sonuc["sol0"], sonuc["degisken"])
            sonuc["izgara_alt"], sonuc["izgara_ust"] = alt, ust
            s = sonuc.get("sinir")
            # Ikili aramanin hassasiyeti kadar pay birakilir
            pay = DEGISKENLER[sonuc["degisken"]]["hassasiyet"]
            sonuc["izgarayla_uyumlu"] = (s is not None and alt is not None
                                         and alt - pay <= s <= ust + pay)
            ekle(SONUC_CSV, [sonuc])
            ekle(DENEME_CSV, denemeler)
            if s is None:
                print(f"ana={sonuc['ana0']} sol={sonuc['sol0']:.2f} | "
                      f"{sonuc['degisken']}: {sonuc['durum']}")
            else:
                print(f"ana={sonuc['ana0']} sol={sonuc['sol0']:.2f} | "
                      f"{sonuc['degisken']:9s} {sonuc['baslangic']} -> {s} "
                      f"(%{sonuc['yuzde_degisim']} azaltma) "
                      f"| izgara araligi [{alt}, {ust}] uyumlu={sonuc['izgarayla_uyumlu']} "
                      f"| {sonuc['simulasyon']} sim")
    print("Bitti. Sonuclar:", KLASOR)
