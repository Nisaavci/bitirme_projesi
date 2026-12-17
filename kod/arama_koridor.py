"""
Deney 07: Koridorda cok degiskenli kritik senaryo aramasi (Formdaki Adim 6)

Alti degiskenli bir senaryo uzayinda dort arama yontemi ayni simulasyon
butcesiyle karsilastirilir. Bu uzayda izgara taramasi imkansiz oldugu icin
(10 deger/degisken -> 1 milyon senaryo), arama yontemlerinin gercek degeri
burada olculur.

Basarisizlik olcutu: DOLAYLI ETKI (kazanin kapattigi yolu kullanmayan araclar).
Tum araclara gore olcut de kaydedilir.

Adimlar:
 1. Referans kumesi: uzaydan rastgele secilen REFERANS_SAYISI senaryo bir kez
    calistirilir. Yontemlerin "sinir dogrulugu" bu kume uzerinde olculur.
 2. Her yontem TEKRAR_SAYISI kez, farkli arama tohumlariyla calistirilir.
"""

from simulasyon import senaryo_degerlendir   # libsumo once yuklensin

import csv
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
from scipy.stats import qmc

# Aranan kontrol yontemi komut satirindan verilebilir:
#   python kod\arama_koridor.py            -> arac algilamali (Deney 07)
#   python kod\arama_koridor.py gecikme    -> gecikme temelli (Saglamlik testi 4)
KONTROL = sys.argv[1] if len(sys.argv) > 1 else "aracalgilamali"

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / ("07_koridor_arama" if KONTROL == "aracalgilamali"
                               else f"07_koridor_arama_{KONTROL}")
REFERANS_CSV = KLASOR / "referans.csv"
DEGERLENDIRME_CSV = KLASOR / "degerlendirmeler.csv"
OZET_CSV = KLASOR / "ozet.csv"

# --- Deney ayarlari ---
SEEDLER = (1, 2, 3, 4, 5)
BUTCE = 200                               # simulasyon (seedler dahil)
SENARYO_SAYISI = BUTCE // len(SEEDLER)    # = 40 senaryo
TEKRAR_SAYISI = 20                        # her yontem 20 farkli arama tohumuyla
REFERANS_SAYISI = 200                     # referans kumesindeki senaryo sayisi
YONTEMLER = ["rastgele", "lhs", "bayesci", "evrimsel"]
SAG_ORAN = 0.10
KAZA_SERIT = 2                            # kaza yolu tamamen kapatiyor

# --- Arama uzayi: (alt sinir, ust sinir) ---
# Araliklar, rastgele secilen bir senaryonun basarisiz olma ihtimali ~%25 olacak
# sekilde secildi: basarisizlik ne cok kolay ne cok zor bulunsun ki yontemler ayrissin.
UZAY = {
    "ana_talep":    (300, 1000),   # arac/saat/yon
    "yan_talep":    (100, 400),    # arac/saat/yon
    "sol_oran":     (0.0, 0.25),
    "kaza_suresi":  (0, 600),      # sn (0 = kaza yok)
    "kaza_konumu":  (20, 250),     # m, B kavsagina uzaklik
    "tikama_orani": (0.0, 1.0),
}
DEGISKENLER = list(UZAY)
ALT = np.array([UZAY[k][0] for k in DEGISKENLER], float)
UST = np.array([UZAY[k][1] for k in DEGISKENLER], float)
# Cesitlilik icin her degisken 2 dilime (alt/ust yari) bolunur: 2^6 = 64 bolge
DILIM = 2

optuna.logging.set_verbosity(optuna.logging.WARNING)


def olcekle(birim):
    """0-1 arasindaki noktayi (veya noktalari) gercek degerlere cevirir."""
    return ALT + np.asarray(birim) * (UST - ALT)


def birime(x):
    return (np.asarray(x, float) - ALT) / (UST - ALT)


def degerlendir(x):
    """Bir senaryoyu calistirir. x: DEGISKENLER sirasinda degerler."""
    p = dict(zip(DEGISKENLER, x))
    p["ana_talep"] = int(round(p["ana_talep"]))
    p["yan_talep"] = int(round(p["yan_talep"]))
    p["kaza_suresi"] = int(round(p["kaza_suresi"]))
    p["kaza_konumu"] = int(round(p["kaza_konumu"]))
    p["sol_oran"] = round(p["sol_oran"], 3)
    p["tikama_orani"] = round(p["tikama_orani"], 3)
    ozet, _ = senaryo_degerlendir(
        p["ana_talep"], p["yan_talep"], p["sol_oran"], SAG_ORAN, KONTROL, SEEDLER,
        ag="koridor", kaza_suresi=p["kaza_suresi"], kaza_konumu=p["kaza_konumu"],
        kaza_serit=KAZA_SERIT, tikama_orani=p["tikama_orani"])
    sonuc = dict(p)
    sonuc.update({
        "kontrol": KONTROL,         # hangi yontemle calistirildigi (kontrol icin)
        "kritiklik": ozet["ort_kritiklik_dolayli"],
        "basarisiz": bool(ozet["basarisiz_dolayli"]),
        "kritiklik_tum": ozet["ort_kritiklik"],
        "basarisiz_tum": bool(ozet["basarisiz"]),
        "tasma_suresi": ozet["ort_tasma_suresi"],
    })
    return sonuc


# ---------------------------------------------------------------- referans
def referans_gorevi(i):
    x = olcekle(np.random.default_rng(10_000 + i).random(len(DEGISKENLER)))
    s = degerlendir(x)
    s["no"] = i
    return s


# ---------------------------------------------------------------- arama
def calistir(yontem, tekrar):
    kayitlar = []

    def kaydet(s):
        s.update({"yontem": yontem, "tekrar": tekrar, "sira": len(kayitlar) + 1,
                  "simulasyon": (len(kayitlar) + 1) * len(SEEDLER)})
        kayitlar.append(s)
        return s

    if yontem in ("rastgele", "lhs"):
        if yontem == "rastgele":
            birim = np.random.default_rng(tekrar).random((SENARYO_SAYISI, len(DEGISKENLER)))
        else:
            birim = qmc.LatinHypercube(d=len(DEGISKENLER), seed=tekrar).random(SENARYO_SAYISI)
        for b in birim:
            kaydet(degerlendir(olcekle(b)))
    else:
        if yontem == "bayesci":
            ornekleyici = optuna.samplers.TPESampler(seed=tekrar, n_startup_trials=10)
        else:
            ornekleyici = optuna.samplers.NSGAIISampler(seed=tekrar, population_size=8)
        calisma = optuna.create_study(direction="minimize", sampler=ornekleyici)

        def amac(deneme):
            x = [deneme.suggest_float(k, *UZAY[k]) for k in DEGISKENLER]
            s = kaydet(degerlendir(x))
            return max(-1.0, min(1.0, s["kritiklik"]))   # derin basarisizliklar esit

        calisma.optimize(amac, n_trials=SENARYO_SAYISI)
    return kayitlar


def cesitlilik(basarisizlar):
    """Bulunan basarisiz senaryolarin kac farkli bolgeye dagildigi."""
    if not basarisizlar:
        return 0
    b = birime([[s[k] for k in DEGISKENLER] for s in basarisizlar])
    hucre = np.minimum((b * DILIM).astype(int), DILIM - 1)
    return len({tuple(h) for h in hucre})


def sinir_dogrulugu(kayitlar, referans):
    """Denenen senaryolardan en yakin komsu ile referans kumesini tahmin eder."""
    X = birime([[s[k] for k in DEGISKENLER] for s in kayitlar])
    y = np.array([s["basarisiz"] for s in kayitlar])
    R = birime(referans[DEGISKENLER].values)
    en_yakin = np.argmin(((R[:, None, :] - X[None, :, :]) ** 2).sum(-1), axis=1)
    return float((y[en_yakin] == referans["basarisiz"].values).mean())


def gorev(arg):
    yontem, tekrar = arg
    basla = time.time()
    kayitlar = calistir(yontem, tekrar)
    referans = pd.read_csv(REFERANS_CSV)
    basarisizlar = [s for s in kayitlar if s["basarisiz"]]
    ozet = {
        "yontem": yontem, "tekrar": tekrar, "butce": BUTCE,
        "bulunan_basarisiz": len(basarisizlar),
        "ilk_basarisizlik_sim": basarisizlar[0]["simulasyon"] if basarisizlar else "",
        "cesitlilik": cesitlilik(basarisizlar),
        "en_dusuk_kritiklik": min(s["kritiklik"] for s in kayitlar),
        "sinir_dogrulugu": round(sinir_dogrulugu(kayitlar, referans), 3),
        "sure_sn": round(time.time() - basla, 1),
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
    print(f"Kontrol yontemi: {KONTROL}  ->  sonuclar: {KLASOR}")
    cekirdek = max(1, (os.cpu_count() or 2) - 1)

    # 1) Referans kumesi (bir kez)
    if not REFERANS_CSV.exists():
        print(f"Referans kumesi: {REFERANS_SAYISI} senaryo x {len(SEEDLER)} seed")
        with Pool(cekirdek) as havuz:
            referans = havuz.map(referans_gorevi, range(REFERANS_SAYISI))
        ekle(REFERANS_CSV, referans)
        oran = sum(s["basarisiz"] for s in referans) / len(referans)
        print(f"Referans kumesi hazir. Basarisiz senaryo orani: %{100 * oran:.1f}")

    # 2) Aramalar
    bitti = set()
    if OZET_CSV.exists():
        bitti = {(r["yontem"], int(r["tekrar"]))
                 for r in csv.DictReader(open(OZET_CSV, encoding="utf-8"))}
    gorevler = [(y, t) for t in range(TEKRAR_SAYISI) for y in YONTEMLER
                if (y, t) not in bitti]
    print(f"{len(gorevler)} arama x {BUTCE} simulasyon = {len(gorevler) * BUTCE} simulasyon")
    basla = time.time()
    with Pool(cekirdek) as havuz:
        for i, (ozet, kayitlar) in enumerate(havuz.imap_unordered(gorev, gorevler), 1):
            ekle(OZET_CSV, [ozet])
            ekle(DEGERLENDIRME_CSV, kayitlar)
            kalan = (time.time() - basla) / i * (len(gorevler) - i)
            print(f"[{i}/{len(gorevler)}] {ozet['yontem']:9s} tekrar={ozet['tekrar']:2d} "
                  f"basarisiz={ozet['bulunan_basarisiz']:2d} cesitlilik={ozet['cesitlilik']:2d} "
                  f"dogruluk={ozet['sinir_dogrulugu']:.3f} | kalan ~{kalan/60:.1f} dk")
    print("Bitti. Sonuclar:", KLASOR)
