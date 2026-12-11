"""
Simulasyon calistirma ve olcum (Formdaki Adim 4 ve Adim 5)

Bir senaryoyu (talep + donus oranlari) secilen kontrol yontemiyle
SUMO'da calistirir; gecikme, kuyruk, bekleme suresi ve kritiklik
puanini hesaplar. Ayni senaryoyu farkli seed'lerle tekrarlar.
"""

import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import sys

# SUMO kurulumu, kendi "tools" klasorunu PYTHONPATH'e ekliyor. Bu klasordeki
# traci/libsumo, sanal ortamdaki (venv) paketlerin onune gecip hizli libsumo'nun
# yuklenmesini engelleyebiliyor. Bu yuzden o klasoru arama yolundan cikariyoruz.
sys.path = [p for p in sys.path
            if not p.replace("\\", "/").lower().rstrip("/").endswith("sumo/tools")]

try:
    import libsumo as traci   # hizli surum (soket kullanmaz)
except ImportError as hata:
    print("UYARI: libsumo yuklenemedi, yavas TraCI kullaniliyor:", hata)
    import traci

from senaryo_uret import senaryo_uret

PROJE = Path(__file__).resolve().parent.parent
AG = PROJE / "ag" / "kavsak.net.xml"
KONTROLLER = {
    "sabit": PROJE / "ag" / "kontrol_sabit.add.xml",
    "aracalgilamali": PROJE / "ag" / "kontrol_aracalgilamali.add.xml",
    "gecikme": PROJE / "ag" / "kontrol_gecikme.add.xml",
}
GIRIS_YOLLARI = ["W2C", "E2C", "N2C", "S2C"]

SURE = 3600            # simulasyon suresi (sn)
ARAC_BOYU = 7.5        # arac uzunlugu (5 m) + aradaki bosluk (2.5 m)
DEVIR = 90             # sabit zamanli kontrolun devir suresi C (sn)

# Basarisizlik esikleri (theta)
ESIK_GECIKME = 80              # sn/arac, HCM LOS F
ESIK_BEKLEME = 2 * DEVIR       # sn, iki sinyal devri
# Kuyruk esigi (L) ag dosyasindan, serit uzunlugu olarak okunur


def tek_kosu(ana_talep, yan_talep, sol_oran, sag_oran, kontrol, seed):
    """Bir senaryoyu tek bir seed ile calistirir ve olcumleri dondurur."""
    gecici = Path(tempfile.mkdtemp())
    rota = senaryo_uret(ana_talep, yan_talep, sol_oran, sag_oran,
                        gecici / "senaryo.rou.xml")
    tripinfo = gecici / "tripinfo.xml"

    komut = [
        "sumo",
        "-n", str(AG),
        "-r", str(rota),
        "-a", str(KONTROLLER[kontrol]),
        "-e", str(SURE),
        "--seed", str(seed),
        "--tripinfo-output", str(tripinfo),
        "--tripinfo-output.write-unfinished", "true",
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    traci.start(komut)

    # Her giris yolunun seritleri ve uzunluklari
    seritler = []
    for yol in GIRIS_YOLLARI:
        for i in range(traci.edge.getLaneNumber(yol)):
            seritler.append(f"{yol}_{i}")
    L = min(traci.lane.getLength(s) for s in seritler)   # depolama kapasitesi (m)

    yuklenme_zamani = {}   # arac -> simulasyona yuklendigi (girmek istedigi) an
    max_kuyruk = 0.0

    while traci.simulation.getTime() < SURE:
        traci.simulationStep()
        t = traci.simulation.getTime()
        for arac in traci.simulation.getLoadedIDList():
            yuklenme_zamani[arac] = t
        # Kuyruk: serit basina duran arac sayisi x arac boyu
        for s in seritler:
            kuyruk = traci.lane.getLastStepHaltingNumber(s) * ARAC_BOYU
            if kuyruk > max_kuyruk:
                max_kuyruk = kuyruk

    # Simulasyon bittiginde hala aga girememis araclar
    giremeyenler = list(traci.simulation.getPendingVehicles())
    traci.close()

    # Her aracin gecikmesi ve bekleme suresi
    gecikmeler, beklemeler = [], []
    for ti in ET.parse(tripinfo).getroot().iter("tripinfo"):
        giris_bekleme = float(ti.get("departDelay"))
        gecikmeler.append(float(ti.get("timeLoss")) + giris_bekleme)
        beklemeler.append(float(ti.get("waitingTime")) + giris_bekleme)
    for arac in giremeyenler:
        bekleme = SURE - yuklenme_zamani.get(arac, SURE)
        gecikmeler.append(bekleme)
        beklemeler.append(bekleme)
    shutil.rmtree(gecici, ignore_errors=True)   # gecici dosyalari sil

    d = sum(gecikmeler) / len(gecikmeler) if gecikmeler else 0.0
    w = max(beklemeler) if beklemeler else 0.0
    q = max_kuyruk

    # Kritiklik puani: r = min(1 - m_i / theta_i); r < 0 ise basarisiz
    puanlar = {
        "gecikme": 1 - d / ESIK_GECIKME,
        "kuyruk": 1 - q / L,
        "bekleme": 1 - w / ESIK_BEKLEME,
    }
    r = min(puanlar.values())
    neden = min(puanlar, key=puanlar.get)   # puani en dusuk olan olcut

    return {
        "ana_talep": ana_talep, "yan_talep": yan_talep,
        "sol_oran": sol_oran, "sag_oran": sag_oran,
        "kontrol": kontrol, "seed": seed,
        "gecikme": round(d, 2), "max_kuyruk": round(q, 1),
        "max_bekleme": round(w, 1), "kuyruk_esigi": round(L, 1),
        "giremeyen": len(giremeyenler), "arac_sayisi": len(gecikmeler),
        "kritiklik": round(r, 3), "neden": neden, "basarisiz": r < 0,
    }


def senaryo_degerlendir(ana_talep, yan_talep, sol_oran, sag_oran,
                        kontrol, seedler=(1, 2, 3, 4, 5)):
    """Ayni senaryoyu birden fazla seed ile calistirir (Adim 5)."""
    kosular = [tek_kosu(ana_talep, yan_talep, sol_oran, sag_oran, kontrol, s)
               for s in seedler]
    basarisiz_oran = sum(k["basarisiz"] for k in kosular) / len(kosular)
    ozet = {
        "ana_talep": ana_talep, "yan_talep": yan_talep,
        "sol_oran": sol_oran, "sag_oran": sag_oran, "kontrol": kontrol,
        "tekrar": len(kosular),
        "ort_gecikme": round(sum(k["gecikme"] for k in kosular) / len(kosular), 2),
        "ort_kritiklik": round(sum(k["kritiklik"] for k in kosular) / len(kosular), 3),
        "basarisiz_oran": basarisiz_oran,
        "basarisiz": basarisiz_oran >= 0.5,
    }
    return ozet, kosular


if __name__ == "__main__":
    # Deneme: normal ve yogun iki senaryo, uc kontrol yontemi
    for ana, yan in [(500, 200), (1000, 400)]:
        for kontrol in KONTROLLER:
            ozet, _ = senaryo_degerlendir(ana, yan, 0.10, 0.10, kontrol,
                                          seedler=(1, 2, 3))
            print(f"ana={ana:5d} yan={yan:4d} {kontrol:15s} "
                  f"gecikme={ozet['ort_gecikme']:7.2f} sn  "
                  f"kritiklik={ozet['ort_kritiklik']:7.3f}  "
                  f"basarisiz_oran={ozet['basarisiz_oran']:.2f}  "
                  f"BASARISIZ={ozet['basarisiz']}")
