"""
Deney 02: Izgara taramasi (talep x sola donus orani)

Iki degiskeni duzenli bir izgara uzerinde tarar, her noktayi uc kontrol
yontemiyle ve 5 seed ile calistirir. Sonuclar CSV'ye yazilir.

Bu tarama ayni zamanda "gercek basarisizlik haritasi" olarak kullanilacak:
Adim 6'daki arama yontemleri, bu haritayi ne kadar az simulasyonla
bulabildiklerine gore karsilastirilacak.
"""

import csv
import os
import time
from itertools import product
from multiprocessing import Pool
from pathlib import Path

from simulasyon import senaryo_degerlendir, KONTROLLER

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "02_izgara_tarama"
KOSU_CSV = KLASOR / "kosular.csv"     # her seed ayri satir
OZET_CSV = KLASOR / "ozet.csv"        # her senaryo tek satir

# --- Taranacak degerler ---
ANA_TALEPLER = list(range(300, 1201, 100))             # arac/saat/yon
SOL_ORANLAR = [round(0.05 * i, 2) for i in range(9)]   # 0.00 ... 0.40
YAN_KATSAYI = 0.4      # yan yol talebi = 0.4 x ana yol talebi
SAG_ORAN = 0.10        # saga donus orani sabit
SEEDLER = (1, 2, 3, 4, 5)


def gorev(arg):
    ana, sol, kontrol = arg
    ozet, kosular = senaryo_degerlendir(
        ana, round(ana * YAN_KATSAYI), sol, SAG_ORAN, kontrol, SEEDLER)
    return ozet, kosular


def tamamlananlar():
    """Daha once yarida kalmissa, biten senaryolari atlamak icin."""
    if not OZET_CSV.exists():
        return set()
    with open(OZET_CSV, newline="", encoding="utf-8") as f:
        return {(int(r["ana_talep"]), float(r["sol_oran"]), r["kontrol"])
                for r in csv.DictReader(f)}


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
    gorevler = [(a, s, k) for a, s, k in product(ANA_TALEPLER, SOL_ORANLAR, KONTROLLER)
                if (a, s, k) not in bitti]
    toplam = len(gorevler)
    print(f"{toplam} senaryo x {len(SEEDLER)} seed = {toplam * len(SEEDLER)} simulasyon")

    cekirdek = max(1, (os.cpu_count() or 2) - 1)   # bir cekirdegi bilgisayara birak
    basla = time.time()
    with Pool(cekirdek) as havuz:
        for i, (ozet, kosular) in enumerate(havuz.imap_unordered(gorev, gorevler), 1):
            ekle(OZET_CSV, [ozet])
            ekle(KOSU_CSV, kosular)
            gecen = time.time() - basla
            kalan = gecen / i * (toplam - i)
            print(f"[{i}/{toplam}] ana={ozet['ana_talep']} sol={ozet['sol_oran']:.2f} "
                  f"{ozet['kontrol']:15s} r={ozet['ort_kritiklik']:7.3f} "
                  f"| kalan ~{kalan/60:.1f} dk")
    print("Bitti. Sonuclar:", KLASOR)
