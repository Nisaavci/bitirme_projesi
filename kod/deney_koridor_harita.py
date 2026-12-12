"""
Deney 06: Koridorda basarisizlik haritasi (talep x kaza suresi)

Uc kavsakli koridorda, B kavsaginin cikisinda yolu tamamen kapatan bir kaza
icin ana yol talebi ve kaza suresi taranir. Her nokta uc kontrol yontemiyle,
iki surucu davranisiyla (tikama orani 0 ve 0.3) ve 5 seed ile calistirilir.

Olculenler: kritiklik puani (basarisizlik) ve komsu kavsaga tasma suresi.
"""

from simulasyon import senaryo_degerlendir, KONTROL_ADLARI   # libsumo once yuklensin

import csv
import os
import time
from itertools import product
from multiprocessing import Pool
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "06_koridor_harita"
KOSU_CSV = KLASOR / "kosular.csv"
OZET_CSV = KLASOR / "ozet.csv"

ANA_TALEPLER = list(range(400, 1201, 100))            # arac/saat/yon
KAZA_SURELERI = [0, 120, 240, 360, 480, 600, 900]      # sn (0 = kaza yok)
TIKAMA_ORANLARI = [0.0, 0.3]
SOL_ORAN, SAG_ORAN, YAN_KATSAYI = 0.10, 0.10, 0.4
KAZA_SERIT, KAZA_KONUMU = 2, 60                        # yol tamamen kapali, B'den 60 m
SEEDLER = (1, 2, 3, 4, 5)


def gorev(arg):
    ana, kaza, tikama, kontrol = arg
    ozet, kosular = senaryo_degerlendir(
        ana, round(ana * YAN_KATSAYI), SOL_ORAN, SAG_ORAN, kontrol, SEEDLER,
        ag="koridor", kaza_suresi=kaza, kaza_serit=KAZA_SERIT,
        kaza_konumu=KAZA_KONUMU, tikama_orani=tikama)
    return ozet, kosular


def tamamlananlar():
    if not OZET_CSV.exists():
        return set()
    with open(OZET_CSV, newline="", encoding="utf-8") as f:
        return {(int(r["ana_talep"]), int(r["kaza_suresi"]), float(r["tikama_orani"]),
                 r["kontrol"]) for r in csv.DictReader(f)}


def ekle(dosya, satirlar):
    yeni = not dosya.exists()
    with open(dosya, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    bitti = tamamlananlar()
    gorevler = [g for g in product(ANA_TALEPLER, KAZA_SURELERI, TIKAMA_ORANLARI,
                                   KONTROL_ADLARI) if g not in bitti]
    # Uzun suren (yuksek talep, uzun kaza) gorevler once baslasin, sona yigilmasin
    gorevler.sort(key=lambda g: -(g[0] + g[1]))
    toplam = len(gorevler)
    print(f"{toplam} senaryo x {len(SEEDLER)} seed = {toplam * len(SEEDLER)} simulasyon")

    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    basla = time.time()
    with Pool(cekirdek) as havuz:
        for i, (ozet, kosular) in enumerate(havuz.imap_unordered(gorev, gorevler), 1):
            ekle(OZET_CSV, [ozet])
            ekle(KOSU_CSV, kosular)
            kalan = (time.time() - basla) / i * (toplam - i)
            print(f"[{i}/{toplam}] ana={ozet['ana_talep']} kaza={ozet['kaza_suresi']} "
                  f"tikama={ozet['tikama_orani']} {ozet['kontrol']:15s} "
                  f"r={ozet['ort_kritiklik']:7.3f} tasma={ozet['ort_tasma_suresi']:6.1f} "
                  f"| kalan ~{kalan/60:.1f} dk")
    print("Bitti. Sonuclar:", KLASOR)
