"""
Sağlamlık testi 2: Seed sayısı yeterli mi?

Deney 02 (tek kavşak, tüm ızgara) ve Deney 06 (koridor, tıkama 0) senaryoları
mevcut 5 seed'e ek olarak 15 seed daha (6-20) ile çalıştırılır. Sonra:
  - Referans karar: 20 seed'in çoğunluğu
  - Kullandığımız karar: seed 1-5'in çoğunluğu
  - Seed sayısı k = 3, 5, 10 için: 20 seed arasından rastgele k tanesi seçilip
    (200 kez) verilen kararın referansla ne sıklıkla örtüştüğü
Koridorda karar, dolaylı etki ölçütüne göredir (Deney 06-08 ile aynı).

Kullanım:
  python kod\\seed_testi.py          -> ek simülasyonları çalıştırır ve analiz eder
  python kod\\seed_testi.py analiz   -> sadece analiz (simülasyonlar bittiyse)
"""

from simulasyon import tek_kosu   # libsumo önce yüklensin

import csv
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
KLASOR = PROJE / "deneyler" / "10_seed_testi"
EK_SEEDLER = range(6, 21)
K_DEGERLERI = [3, 5, 10]
BOOTSTRAP = 200

DENEYLER = {
    "02": {"klasor": PROJE / "deneyler" / "02_izgara_tarama", "filtre": None,
           "anahtar": ["kontrol", "ana_talep", "sol_oran"], "ek": "",
           "ad": "Tek kavşak (Deney 02)"},
    "06": {"klasor": PROJE / "deneyler" / "06_koridor_harita", "filtre": "tikama_orani == 0",
           "anahtar": ["kontrol", "ana_talep", "kaza_suresi"], "ek": "_dolayli",
           "ad": "Koridor (Deney 06, dolaylı etki)"},
}
OLAY_ALANLARI = ["kaza_suresi", "kaza_konumu", "kaza_serit", "serit_kapali", "ag", "tikama_orani"]


def gorev(arg):
    deney, p, seed = arg
    olay = {k: p[k] for k in OLAY_ALANLARI if k in p}
    if "serit_kapali" in olay:
        olay["serit_kapali"] = str(olay["serit_kapali"]) == "True"
    sonuc = tek_kosu(int(p["ana_talep"]), int(p["yan_talep"]), float(p["sol_oran"]),
                     float(p["sag_oran"]), p["kontrol"], seed, **olay)
    sonuc["deney"] = deney
    return sonuc


def simule_et():
    KLASOR.mkdir(parents=True, exist_ok=True)
    gorevler = []
    for deney, ayar in DENEYLER.items():
        dosya = KLASOR / f"ek_kosular_{deney}.csv"
        bitti = set()
        if dosya.exists():
            e = pd.read_csv(dosya)
            bitti = set(zip(*[e[a].astype(str) for a in ayar["anahtar"]], e["seed"]))
        ozet = pd.read_csv(ayar["klasor"] / "ozet.csv")
        if ayar["filtre"]:
            ozet = ozet.query(ayar["filtre"])
        for p in ozet.to_dict("records"):
            for s in EK_SEEDLER:
                if (*[str(p[a]) for a in ayar["anahtar"]], s) not in bitti:
                    gorevler.append((deney, p, s))
    # Uzun sürenler (yüksek talep, uzun kaza) önce başlasın
    gorevler.sort(key=lambda g: -(g[1]["ana_talep"] + g[1].get("kaza_suresi", 0)))
    print(f"{len(gorevler)} ek simülasyon çalışacak")
    if not gorevler:
        return
    cekirdek = max(1, (os.cpu_count() or 2) - 1)
    basla, yazicilar, dosyalar = time.time(), {}, {}
    try:
        with Pool(cekirdek) as havuz:
            for i, k in enumerate(havuz.imap_unordered(gorev, gorevler, chunksize=4), 1):
                d = k.pop("deney")
                if d not in yazicilar:
                    yol = KLASOR / f"ek_kosular_{d}.csv"
                    yeni = not yol.exists()
                    dosyalar[d] = open(yol, "a", newline="", encoding="utf-8")
                    yazicilar[d] = csv.DictWriter(dosyalar[d], fieldnames=list(k.keys()))
                    if yeni:
                        yazicilar[d].writeheader()
                yazicilar[d].writerow(k)
                if i % 100 == 0 or i == len(gorevler):
                    for f in dosyalar.values():
                        f.flush()
                    kalan = (time.time() - basla) / i * (len(gorevler) - i)
                    print(f"[{i}/{len(gorevler)}] kalan ~{kalan/60:.1f} dk")
    finally:
        for f in dosyalar.values():
            f.close()


def analiz():
    rng = np.random.default_rng(0)
    satirlar, ornekler = [], {}
    for deney, ayar in DENEYLER.items():
        ek = KLASOR / f"ek_kosular_{deney}.csv"
        if not ek.exists():
            continue
        k = pd.concat([pd.read_csv(ayar["klasor"] / "kosular.csv"), pd.read_csv(ek)])
        if ayar["filtre"]:
            k = k.query(ayar["filtre"])
        b = f"basarisiz{ayar['ek']}"
        tablo = k.pivot_table(index=ayar["anahtar"], columns="seed", values=b,
                              aggfunc="first").astype(float)
        tablo = tablo.dropna()          # 20 seed'i tamamlanmış senaryolar
        M = tablo.values                # senaryo x 20 seed (1 = başarısız)
        n_seed = M.shape[1]
        referans = M.mean(axis=1) >= 0.5
        bes = M[:, :5].mean(axis=1) >= 0.5
        satirlar.append({"deney": deney, "senaryo": len(M), "seed": n_seed, "k": "1-5 (kullanılan)",
                         "uyum_%": round(100 * (bes == referans).mean(), 1),
                         "uyum_alt_%": np.nan, "uyum_ust_%": np.nan})
        for kk in [k_ for k_ in K_DEGERLERI if k_ < n_seed]:
            uyum = []
            for _ in range(BOOTSTRAP):
                sec = rng.choice(n_seed, kk, replace=False)
                uyum.append((M[:, sec].mean(axis=1) >= 0.5) == referans)
            uyum = np.array(uyum).mean(axis=1) * 100
            satirlar.append({"deney": deney, "senaryo": len(M), "seed": n_seed, "k": kk,
                             "uyum_%": round(uyum.mean(), 1),
                             "uyum_alt_%": round(np.percentile(uyum, 2.5), 1),
                             "uyum_ust_%": round(np.percentile(uyum, 97.5), 1)})
        # Kararı değişen senaryolar: başarısızlık oranı 20 seed'de 0,5'e ne kadar yakın?
        oran20 = M.mean(axis=1)
        farkli = bes != referans
        ornekler[deney] = (oran20, farkli)
        print(f"Deney {deney}: kararı değişen {farkli.sum()} senaryonun 20 seed'deki "
              f"başarısızlık oranları: {np.round(np.sort(oran20[farkli]), 2).tolist()}")

    t = pd.DataFrame(satirlar)
    t.to_csv(KLASOR / "seed_uyumu.csv", index=False)
    print("\n=== Seed sayısına göre karar uyumu (referans: 20 seed çoğunluğu) ===")
    print(t.to_string(index=False))

    # Grafik
    fig, ax = plt.subplots(figsize=(6.5, 4), constrained_layout=True)
    renk = {"02": "#257de0", "06": "#ec4647"}
    for deney, g in t[t["k"] != "1-5 (kullanılan)"].groupby("deney"):
        x = g["k"].astype(int)
        ax.errorbar(x, g["uyum_%"], yerr=[g["uyum_%"] - g["uyum_alt_%"], g["uyum_ust_%"] - g["uyum_%"]],
                    marker="o", capsize=4, lw=2, color=renk[deney], label=DENEYLER[deney]["ad"])
        kul = t[(t.deney == deney) & (t.k == "1-5 (kullanılan)")]["uyum_%"].iloc[0]
        ax.scatter([5], [kul], marker="*", s=180, color=renk[deney], edgecolors="white", zorder=4)
    ax.scatter([], [], marker="*", s=120, color="#8a8a8a", label="Kullanılan seed'ler (1–5)")
    ax.set_xticks(K_DEGERLERI)
    ax.set_xlabel("Senaryo başına seed sayısı")
    ax.set_ylabel("20 seed'li kararla uyum (%)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
    ax.grid(axis="y", color="#e5e5e5")
    for kenar in ("top", "right"):
        ax.spines[kenar].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    (PROJE / "sekiller").mkdir(exist_ok=True)
    for u in ("png", "pdf"):
        fig.savefig(PROJE / "sekiller" / f"seed_testi.{u}", dpi=300)
    print("\nKaydedildi:", KLASOR, "ve sekiller/seed_testi.png")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "analiz":
        simule_et()
    analiz()
