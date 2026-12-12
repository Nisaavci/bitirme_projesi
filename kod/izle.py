"""
Bir senaryoyu sumo-gui'de izlemek ve ekran goruntusu almak icin.

Ornek kullanim:
  python kod\\izle.py --olay kaza_tam --talep 800 --sure 300
  python kod\\izle.py --olay kaza_1serit --talep 1000 --sure 1800
  python kod\\izle.py --olay serit --talep 1000
  python kod\\izle.py --olay yok --talep 1000 --kontrol sabit
  python kod\\izle.py --ag koridor --olay kaza_tam --talep 800 --sure 900
  python kod\\izle.py --ag koridor --olay kaza_tam --talep 800 --sure 900 --tikama 0.3

Kaza aninin oncesi ve sonrasi yavaslatilarak gosterilir; diger kisimlar hizli
gecer. --ekran verilirse belirli anlarda sekiller klasorune goruntu kaydedilir.
"""

import argparse
import sys
import time
from pathlib import Path

# GUI icin libsumo degil, normal TraCI kullanilir (sumo-gui penceresine baglanir)
sys.path = [p for p in sys.path
            if not p.replace("\\", "/").lower().rstrip("/").endswith("sumo/tools")]
import traci

from simulasyon import (AGLAR, KONTROL_ADLARI, SURE, KAZA_BASLANGIC, KAZA_BOYU,
                        SERIT_KAPANMA_BOYU, SERIT_KAPANMA_UZAKLIK)

PROJE = Path(__file__).resolve().parent.parent
GORUNUM = "View #0"


def engel_koy(arac_id, yol, serit, konum, boy, sure):
    tip = f"engel_{boy}"
    if tip not in traci.vehicletype.getIDList():
        traci.vehicletype.copy("DEFAULT_VEHTYPE", tip)
        traci.vehicletype.setLength(tip, boy)
        traci.vehicletype.setColor(tip, (230, 30, 30, 255))   # engeller kirmizi
    traci.route.add(f"rota_{arac_id}", [yol])
    traci.vehicle.add(arac_id, f"rota_{arac_id}", typeID=tip, departLane=str(serit),
                      departPos=str(konum), departSpeed="0")
    traci.vehicle.setStop(arac_id, yol, pos=konum, laneIndex=serit, duration=sure)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ag", choices=list(AGLAR), default="kavsak",
                   help="kavsak (tek kavsak) veya koridor (uc kavsak)")
    p.add_argument("--olay", choices=["yok", "kaza_tam", "kaza_1serit", "serit"],
                   default="kaza_tam")
    p.add_argument("--talep", type=int, default=800, help="ana yol talebi (arac/saat/yon)")
    p.add_argument("--sol", type=float, default=0.05, help="sola donus orani")
    p.add_argument("--kontrol", choices=KONTROL_ADLARI, default="aracalgilamali")
    p.add_argument("--sure", type=int, default=300, help="kaza suresi (sn)")
    p.add_argument("--konum", type=int, default=60, help="kazanin kavsaga uzakligi (m)")
    p.add_argument("--tikama", type=float, default=0.0,
                   help="kavsagi tikayan surucu orani (0-1); bu araclar turuncu gorunur")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--yavas", type=float, default=0.1,
                   help="yavas kisimda adim basina bekleme (sn)")
    p.add_argument("--ekran", action="store_true", help="ekran goruntusu kaydet")
    a = p.parse_args()

    A = AGLAR[a.ag]
    rota = PROJE / "senaryolar" / "izle.rou.xml"
    A["senaryo"](a.talep, round(a.talep * 0.4), a.sol, 0.10, rota, a.tikama)

    traci.start(["sumo-gui", "-n", str(A["ag"]), "-r", str(rota),
                 "-a", str(A["kontroller"][a.kontrol]), "-e", str(SURE),
                 "--seed", str(a.seed), "--time-to-teleport", "-1",
                 "--start", "--quit-on-end", "--delay", "0", "--no-warnings"])
    # Kamerayi ayarla (netconvert koordinatlari kaydirdigi icin konumlar agdan okunur)
    if a.ag == "kavsak":
        cx, cy = traci.junction.getPosition("C")
        traci.gui.setBoundary(GORUNUM, cx - 200, cy - 130, cx + 330, cy + 130)
    else:
        ax_, ay = traci.junction.getPosition("A")
        cx, cy = traci.junction.getPosition("C")
        traci.gui.setBoundary(GORUNUM, ax_ - 120, ay - 170, cx + 120, cy + 170)

    kaza = a.olay in ("kaza_tam", "kaza_1serit")
    if a.olay == "serit":
        L = traci.lane.getLength(f"{A['serit_yolu']}_0")
        engel_koy("engel_serit", A["serit_yolu"], 0, L - SERIT_KAPANMA_UZAKLIK,
                  SERIT_KAPANMA_BOYU, 10 * SURE)
        yavas_bas, bitis = 300, 900
        anlar = {600: "serit_kapanmasi"}
    elif kaza:
        yavas_bas, bitis = KAZA_BASLANGIC - 30, KAZA_BASLANGIC + a.sure + 240
        anlar = {KAZA_BASLANGIC + 60: "kaza_1dk",
                 KAZA_BASLANGIC + max(90, a.sure - 30): "kaza_en_yogun",
                 KAZA_BASLANGIC + a.sure + 120: "kaza_sonrasi"}
    else:
        yavas_bas, bitis = 600, 1200
        anlar = {900: "olay_yok"}

    print(f"Simulasyon hizli ilerliyor; {yavas_bas}. saniyeden itibaren yavaslayacak.")
    while traci.simulation.getTime() < min(bitis, SURE):
        t = traci.simulation.getTime()
        if kaza and t == KAZA_BASLANGIC:
            serit_sayisi = 2 if a.olay == "kaza_tam" else 1
            for i in range(serit_sayisi):
                engel_koy(f"engel_kaza{i}", A["kaza_yolu"], i, a.konum + KAZA_BOYU,
                          KAZA_BOYU, a.sure)
            print(f"t={t:.0f} sn: KAZA! {serit_sayisi} serit, {a.sure} sn boyunca kapali.")
        if a.ekran and t in anlar:
            ek = f"_tikama{int(a.tikama * 100)}" if a.tikama > 0 else ""
            dosya = PROJE / "sekiller" / f"gui_{a.ag}_{anlar[t]}_{a.kontrol}_{a.talep}{ek}.png"
            traci.gui.screenshot(GORUNUM, str(dosya), width=1600, height=800)
            print("Ekran goruntusu:", dosya)
        traci.simulationStep()
        if t >= yavas_bas:
            time.sleep(a.yavas)
    print("Bitti.")
    traci.close()


if __name__ == "__main__":
    main()
