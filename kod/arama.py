"""
Deney 03: Sinirli simulasyon butcesiyle kritik senaryo aramasi (Formdaki Adim 6)

Dort arama yontemi ayni butce ile karsilastirilir:
  rastgele  : senaryolar rastgele secilir (temel yontem)
  lhs       : Latin Hiperkup orneklemesi, degisken uzayini duzenli kaplar
  bayesci   : onceki sonuclardan model kurar, kritik olma ihtimali yuksek yeri dener
  evrimsel  : iyi (kritik) senaryolari degistirip birlestirerek yeni senaryo uretir

Her senaryo 5 seed ile calistirilir; her seed butceden 1 simulasyon dusurur.
Her yontem farkli arama tohumlariyla birkac kez tekrarlanir, cunku
yontemlerin kendisi de rastgelelik icerir.
"""

# ONEMLI: simulasyon (libsumo) diger kutuphanelerden ONCE ice aktarilmali.
# Windows'ta numpy/scipy/optuna once yuklenirse, libsumo'nun ihtiyac duydugu
# bazi DLL'lerin farkli surumleri bellege girip libsumo'nun yuklenmesini
# engelleyebiliyor ("Belirtilen yordam bulunamadi" hatasi).
from simulasyon import senaryo_degerlendir

import csv
import os
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
from scipy.stats import qmc

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "03_arama"
DEGERLENDIRME_CSV = KLASOR / "degerlendirmeler.csv"   # denenen her senaryo
OZET_CSV = KLASOR / "ozet.csv"                       # her (yontem, tekrar) icin sonuc
IZGARA = PROJE / "deneyler" / "02_izgara_tarama" / "ozet.csv"

# --- Deney ayarlari ---
KONTROL = "aracalgilamali"       # aranan sistem
SEEDLER = (1, 2, 3, 4, 5)        # her senaryo icin simulasyon tekrarlari
BUTCE = 100                      # toplam simulasyon sayisi (seedler dahil)
SENARYO_SAYISI = BUTCE // len(SEEDLER)   # = 20 senaryo
TEKRARLAR = range(20)            # her yontem 20 farkli arama tohumuyla (once 5 idi)
YONTEMLER = ["rastgele", "lhs", "bayesci", "evrimsel"]

# Arama uzayi (Deney 02 ile ayni, karsilastirilabilsin diye)
ANA_MIN, ANA_MAX = 300, 1200     # ana yol talebi (arac/saat/yon)
SOL_MIN, SOL_MAX = 0.0, 0.40     # sola donus orani
YAN_KATSAYI = 0.4
SAG_ORAN = 0.10

optuna.logging.set_verbosity(optuna.logging.WARNING)


def degerlendir(ana, sol):
    """Bir senaryoyu calistirir; (kirpilmis kritiklik, basarisiz mi) dondurur."""
    ana = int(round(ana))
    sol = round(float(sol), 3)
    ozet, _ = senaryo_degerlendir(ana, round(ana * YAN_KATSAYI), sol, SAG_ORAN,
                                  KONTROL, SEEDLER)
    # Puani -1..1 arasina kirpiyoruz: cok derin basarisizliklar arasinda ayrim
    # yapmak gereksiz; amac farkli kritik bolgeleri bulmak.
    r = max(-1.0, min(1.0, ozet["ort_kritiklik"]))
    return ana, sol, r, bool(ozet["basarisiz"])


def olcekle(birim):
    """0-1 arasindaki noktalari gercek degisken araligina cevirir."""
    return (ANA_MIN + birim[:, 0] * (ANA_MAX - ANA_MIN),
            SOL_MIN + birim[:, 1] * (SOL_MAX - SOL_MIN))


def calistir(yontem, tekrar):
    kayitlar = []

    def kaydet(ana, sol, r, basarisiz):
        kayitlar.append({"yontem": yontem, "tekrar": tekrar,
                         "sira": len(kayitlar) + 1,
                         "simulasyon": (len(kayitlar) + 1) * len(SEEDLER),
                         "ana_talep": ana, "sol_oran": sol,
                         "kritiklik": round(r, 3), "basarisiz": basarisiz})

    if yontem in ("rastgele", "lhs"):
        if yontem == "rastgele":
            birim = np.random.default_rng(tekrar).random((SENARYO_SAYISI, 2))
        else:
            birim = qmc.LatinHypercube(d=2, seed=tekrar).random(SENARYO_SAYISI)
        for a, s in zip(*olcekle(birim)):
            kaydet(*degerlendir(a, s))
    else:
        if yontem == "bayesci":
            ornekleyici = optuna.samplers.TPESampler(seed=tekrar, n_startup_trials=5)
        else:
            ornekleyici = optuna.samplers.NSGAIISampler(seed=tekrar, population_size=5)
        calisma = optuna.create_study(direction="minimize", sampler=ornekleyici)

        def amac(deneme):
            a = deneme.suggest_float("ana_talep", ANA_MIN, ANA_MAX)
            s = deneme.suggest_float("sol_oran", SOL_MIN, SOL_MAX)
            sonuc = degerlendir(a, s)
            kaydet(*sonuc)
            return sonuc[2]          # kritiklik ne kadar dusukse o kadar "iyi"

        calisma.optimize(amac, n_trials=SENARYO_SAYISI)
    return kayitlar


def sinir_dogrulugu(kayitlar, gercek):
    """
    Yontemin denedigi senaryolardan, izgaradaki her noktanin basarili mi
    basarisiz mi oldugunu en yakin komsu ile tahmin eder ve gercek haritayla
    karsilastirir. 1.0 = haritanin tamami dogru tahmin edildi.
    """
    def norm(a, s):
        return np.column_stack([(a - ANA_MIN) / (ANA_MAX - ANA_MIN),
                                (s - SOL_MIN) / (SOL_MAX - SOL_MIN)])
    X = norm(np.array([k["ana_talep"] for k in kayitlar], float),
             np.array([k["sol_oran"] for k in kayitlar], float))
    y = np.array([k["basarisiz"] for k in kayitlar])
    G = norm(gercek["ana_talep"].values.astype(float), gercek["sol_oran"].values)
    en_yakin = np.argmin(((G[:, None, :] - X[None, :, :]) ** 2).sum(-1), axis=1)
    return float((y[en_yakin] == gercek["basarisiz"].values).mean())


def gorev(arg):
    yontem, tekrar = arg
    basla = time.time()
    kayitlar = calistir(yontem, tekrar)
    sure = time.time() - basla

    gercek = pd.read_csv(IZGARA)
    gercek = gercek[gercek["kontrol"] == KONTROL]
    basarisizlar = [k for k in kayitlar if k["basarisiz"]]
    ozet = {
        "yontem": yontem, "tekrar": tekrar, "butce": BUTCE,
        "bulunan_basarisiz": len(basarisizlar),
        "ilk_basarisizlik_sim": basarisizlar[0]["simulasyon"] if basarisizlar else "",
        "en_dusuk_kritiklik": min(k["kritiklik"] for k in kayitlar),
        "sinir_dogrulugu": round(sinir_dogrulugu(kayitlar, gercek), 3),
        "sure_sn": round(sure, 1),
    }
    return ozet, kayitlar


def ekle(dosya, satirlar):
    yeni = not dosya.exists()
    with open(dosya, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    bitti = set()
    if OZET_CSV.exists():
        bitti = {(r["yontem"], int(r["tekrar"]))
                 for r in csv.DictReader(open(OZET_CSV, encoding="utf-8"))}
    gorevler = [(y, t) for y in YONTEMLER for t in TEKRARLAR if (y, t) not in bitti]
    print(f"{len(gorevler)} arama x {BUTCE} simulasyon = {len(gorevler) * BUTCE} simulasyon")

    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    basla = time.time()
    with Pool(cekirdek) as havuz:
        for i, (ozet, kayitlar) in enumerate(havuz.imap_unordered(gorev, gorevler), 1):
            ekle(OZET_CSV, [ozet])
            ekle(DEGERLENDIRME_CSV, kayitlar)
            kalan = (time.time() - basla) / i * (len(gorevler) - i)
            print(f"[{i}/{len(gorevler)}] {ozet['yontem']:9s} tekrar={ozet['tekrar']} "
                  f"basarisiz={ozet['bulunan_basarisiz']:2d} "
                  f"dogruluk={ozet['sinir_dogrulugu']:.3f} | kalan ~{kalan/60:.1f} dk")
    print("Bitti. Sonuclar:", KLASOR)
