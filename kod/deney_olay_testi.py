"""
Deney 05: Kaza ve serit kapanmasi on testi (tek kavsak)

Kaza ve serit kapanmasi modelinin calistigini dogrular ve etkilerini
uc talep seviyesinde, iki kontrol yontemiyle karsilastirir.
"""

from simulasyon import senaryo_degerlendir   # libsumo once yuklensin

import csv
import os
from itertools import product
from multiprocessing import Pool
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "05_olay_testi"
CSV = KLASOR / "ozet.csv"

TALEPLER = [600, 800, 1000]
SOL_ORAN, SAG_ORAN, YAN_KATSAYI = 0.05, 0.10, 0.4
KONTROLLER = ["sabit", "aracalgilamali"]
SEEDLER = (1, 2, 3, 4, 5)
OLAYLAR = {
    "olay_yok": {},
    "kaza_1serit_30dk": dict(kaza_suresi=1800, kaza_serit=1),
    "kaza_tam_2dk": dict(kaza_suresi=120, kaza_serit=2),
    "kaza_tam_5dk": dict(kaza_suresi=300, kaza_serit=2),
    "serit_kapanmasi": dict(serit_kapali=True),
}


def gorev(arg):
    ana, kontrol, olay = arg
    ozet, kosular = senaryo_degerlendir(ana, round(ana * YAN_KATSAYI), SOL_ORAN,
                                        SAG_ORAN, kontrol, SEEDLER, **OLAYLAR[olay])
    ozet["olay"] = olay
    ozet["ort_max_bekleme"] = round(sum(k["max_bekleme"] for k in kosular) / len(kosular), 1)
    ozet["ort_max_kuyruk"] = round(sum(k["max_kuyruk"] for k in kosular) / len(kosular), 1)
    return ozet


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    gorevler = list(product(TALEPLER, KONTROLLER, OLAYLAR))
    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    with Pool(cekirdek) as havuz:
        sonuclar = havuz.map(gorev, gorevler)
    alanlar = ["olay", "ana_talep", "kontrol", "ort_gecikme", "ort_max_kuyruk",
               "ort_max_bekleme", "ort_kritiklik", "basarisiz_oran", "basarisiz"]
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(sonuclar)
    print(f"{'olay':18s} {'talep':>5s} {'kontrol':15s} {'gecikme':>8s} "
          f"{'kuyruk':>7s} {'bekleme':>8s} {'r':>7s}  basarisiz")
    for o in sorted(sonuclar, key=lambda o: (list(OLAYLAR).index(o["olay"]),
                                             o["kontrol"], o["ana_talep"])):
        print(f"{o['olay']:18s} {o['ana_talep']:5d} {o['kontrol']:15s} "
              f"{o['ort_gecikme']:8.1f} {o['ort_max_kuyruk']:7.1f} "
              f"{o['ort_max_bekleme']:8.1f} {o['ort_kritiklik']:7.3f}  {o['basarisiz']}")
    print("Kaydedildi:", CSV)
