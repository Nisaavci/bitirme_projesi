"""
Simulasyon calistirma ve olcum (Formdaki Adim 3, 4 ve 5)

Bir senaryoyu (talep + donus oranlari + kaza + serit kapanmasi) secilen
kontrol yontemiyle SUMO'da calistirir; gecikme, kuyruk, bekleme suresi ve
kritiklik puanini hesaplar. Ayni senaryoyu farkli seed'lerle tekrarlar.

Kaza ve serit kapanmasi, yola duran bir "engel" araci yerlestirilerek
modellenir. Engel, bulundugu seridi kapatir; diger araclar serit degistirerek
gecmeye calisir, gecemiyorlarsa arkasinda kuyruk olusur.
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

from senaryo_uret import senaryo_uret, koridor_senaryo_uret

PROJE = Path(__file__).resolve().parent.parent
KONTROL_ADLARI = ["sabit", "aracalgilamali", "gecikme"]

# --- Aglar ---
# giris_yollari : kuyrugun olculdugu, isikli kavsaklara giren tum yollar
# ic_yollar     : iki kavsak arasindaki yollar (komsu kavsaga tasma burada olculur)
# kaza_yolu     : kazanin oldugu yol; serit_yolu: serit kapanmasinin oldugu yol
AGLAR = {
    "kavsak": {   # tek kavsak (Deney 01-05)
        "ag": PROJE / "ag" / "kavsak.net.xml",
        "kontroller": {k: PROJE / "ag" / f"kontrol_{k}.add.xml" for k in KONTROL_ADLARI},
        "senaryo": senaryo_uret,
        "giris_yollari": ["W2C", "E2C", "N2C", "S2C"],
        "ic_yollar": [],
        "kaza_yolu": "C2E",   # kavsagin dogu cikisi
        "serit_yolu": "W2C",  # kavsagin bati girisi
    },
    "koridor": {  # ana yol uzerinde A-B-C kavsaklari
        "ag": PROJE / "ag" / "koridor.net.xml",
        "kontroller": {k: PROJE / "ag" / f"koridor_kontrol_{k}.add.xml"
                       for k in KONTROL_ADLARI},
        "senaryo": koridor_senaryo_uret,
        "giris_yollari": ["W2A", "B2A", "AN2A", "AS2A",
                          "A2B", "C2B", "BN2B", "BS2B",
                          "B2C", "E2C", "CN2C", "CS2C"],
        "ic_yollar": ["A2B", "B2A", "B2C", "C2B"],
        "kaza_yolu": "B2C",   # B kavsaginin dogu cikisi (B ile C arasi)
        "serit_yolu": "A2B",  # B kavsaginin bati girisi (A ile B arasi)
    },
}

# Eski kodlarla uyumluluk icin tek kavsak varsayilanlari
AG = AGLAR["kavsak"]["ag"]
KONTROLLER = AGLAR["kavsak"]["kontroller"]
GIRIS_YOLLARI = AGLAR["kavsak"]["giris_yollari"]

SURE = 3600            # simulasyon suresi (sn)
ARAC_BOYU = 7.5        # arac uzunlugu (5 m) + aradaki bosluk (2.5 m)
DEVIR = 90             # sabit zamanli kontrolun devir suresi C (sn)

# Basarisizlik esikleri (theta)
ESIK_GECIKME = 80              # sn/arac, HCM LOS F
ESIK_BEKLEME = 2 * DEVIR       # sn, iki sinyal devri
# Kuyruk esigi (L) ag dosyasindan, serit uzunlugu olarak okunur

# --- Kaza ve serit kapanmasi ayarlari ---
KAZA_YOLU = AGLAR["kavsak"]["kaza_yolu"]
KAZA_BASLANGIC = 900     # kaza simulasyonun 15. dakikasinda olur (sn)
KAZA_BOYU = 10           # kaza alaninin uzunlugu (m)
SERIT_YOLU = AGLAR["kavsak"]["serit_yolu"]
SERIT_KAPANMA_BOYU = 50  # kapali alanin uzunlugu (m), orn. yol calismasi
SERIT_KAPANMA_UZAKLIK = 120  # kapali alanin kavsaktan uzakligi (m)


def yolu_kullanan_akislar(rota_dosyasi, yol):
    """Rota dosyasinda, belirtilen yoldan gecen akislarin (flow) adlarini dondurur."""
    kok = ET.parse(rota_dosyasi).getroot()
    rotalar = {r.get("id"): r.get("edges").split() for r in kok.iter("route")}
    akislar = set()
    for f in kok.iter("flow"):
        yollar = rotalar[f.get("route")] if f.get("route") else [f.get("from"), f.get("to")]
        if yol in yollar:
            akislar.add(f.get("id"))
    return akislar


def kritiklik(d, q, L, w):
    """Kritiklik puani r = min(1 - m_i / theta_i) ve puani en dusuk olcut."""
    puanlar = {"gecikme": 1 - d / ESIK_GECIKME,
               "kuyruk": 1 - q / L,
               "bekleme": 1 - w / ESIK_BEKLEME}
    neden = min(puanlar, key=puanlar.get)
    return puanlar[neden], neden


def engel_koy(arac_id, yol, serit, konum, boy, sure):
    """Belirtilen seride, belirtilen konumda duran bir engel araci yerlestirir."""
    tip = f"engel_{boy}"
    if tip not in traci.vehicletype.getIDList():
        traci.vehicletype.copy("DEFAULT_VEHTYPE", tip)
        traci.vehicletype.setLength(tip, boy)
    rota = f"rota_{arac_id}"
    traci.route.add(rota, [yol])
    traci.vehicle.add(arac_id, rota, typeID=tip, departLane=str(serit),
                      departPos=str(konum), departSpeed="0")
    traci.vehicle.setStop(arac_id, yol, pos=konum, laneIndex=serit, duration=sure)


def tek_kosu(ana_talep, yan_talep, sol_oran, sag_oran, kontrol, seed,
             kaza_suresi=0, kaza_konumu=60, kaza_serit=1, serit_kapali=False,
             ag="kavsak", tikama_orani=0):
    """
    Bir senaryoyu tek bir seed ile calistirir ve olcumleri dondurur.

    ag           : "kavsak" (tek kavsak) veya "koridor" (uc kavsak)
    tikama_orani : kavsagi tikayan (yer yokken kavsaga giren) surucu orani (0-1)
    kaza_suresi  : kazanin suresi (sn); 0 = kaza yok
    kaza_konumu  : kazanin kavsaktan uzakligi (m)
    kaza_serit   : kazanin kapattigi serit sayisi (1 = sag serit, 2 = yolun tamami)
    serit_kapali : True ise ana yol girisinin sag seridi simulasyon boyunca kapali
    """
    A = AGLAR[ag]
    gecici = Path(tempfile.mkdtemp())
    rota = A["senaryo"](ana_talep, yan_talep, sol_oran, sag_oran,
                        gecici / "senaryo.rou.xml", tikama_orani)
    tripinfo = gecici / "tripinfo.xml"
    # Kaza varsa, kazanin kapattigi yoldan gecmesi gereken akislar ("dogrudan etkilenen")
    kaza_akislari = (yolu_kullanan_akislar(rota, A["kaza_yolu"])
                     if kaza_suresi > 0 else set())

    komut = [
        "sumo",
        "-n", str(A["ag"]),
        "-r", str(rota),
        "-a", str(A["kontroller"][kontrol]),
        "-e", str(SURE),
        "--seed", str(seed),
        "--tripinfo-output", str(tripinfo),
        "--tripinfo-output.write-unfinished", "true",
        "--no-step-log", "true",
        "--no-warnings", "true",
        # Sikisan araclarin "isinlanip" kaybolmasini kapat; kilitlenme gercekten olculsun
        "--time-to-teleport", "-1",
    ]
    traci.start(komut)

    if serit_kapali:
        uzunluk = traci.lane.getLength(f"{A['serit_yolu']}_0")
        engel_koy("engel_serit", A["serit_yolu"], 0, uzunluk - SERIT_KAPANMA_UZAKLIK,
                  SERIT_KAPANMA_BOYU, 10 * SURE)

    # Her giris yolunun seritleri ve uzunluklari
    seritler = []
    for yol in A["giris_yollari"]:
        for i in range(traci.edge.getLaneNumber(yol)):
            seritler.append(f"{yol}_{i}")
    L = min(traci.lane.getLength(s) for s in seritler)   # depolama kapasitesi (m)
    # Iki kavsak arasindaki seritler: kuyruk buralarda dolarsa komsu kavsaga tasar
    ic_seritler = {s: traci.lane.getLength(s) for s in seritler
                   if s.rsplit("_", 1)[0] in A["ic_yollar"]}
    tasma_suresi = 0       # en az bir ic seridin tamamen dolu oldugu sure (sn)

    yuklenme_zamani = {}   # arac -> simulasyona yuklendigi (girmek istedigi) an
    max_kuyruk = 0.0
    max_kuyruk_dolayli = 0.0   # kazanin bulundugu yol haric
    kaza_seritleri = {s for s in seritler if s.rsplit("_", 1)[0] == A["kaza_yolu"]}

    while traci.simulation.getTime() < SURE:
        if kaza_suresi > 0 and traci.simulation.getTime() == KAZA_BASLANGIC:
            for i in range(kaza_serit):
                engel_koy(f"engel_kaza{i}", A["kaza_yolu"], i, kaza_konumu + KAZA_BOYU,
                          KAZA_BOYU, kaza_suresi)
        traci.simulationStep()
        t = traci.simulation.getTime()
        for arac in traci.simulation.getLoadedIDList():
            if not arac.startswith("engel"):
                yuklenme_zamani[arac] = t
        # Kuyruk: serit basina duran arac sayisi x arac boyu
        for s in seritler:
            kuyruk = traci.lane.getLastStepHaltingNumber(s) * ARAC_BOYU
            if kuyruk > max_kuyruk:
                max_kuyruk = kuyruk
            if s not in kaza_seritleri and kuyruk > max_kuyruk_dolayli:
                max_kuyruk_dolayli = kuyruk
        # Komsu kavsaga tasma: bir ic serit sona bir arac kalacak kadar dolduysa
        if any(traci.lane.getLastStepHaltingNumber(s) * ARAC_BOYU >= uz - ARAC_BOYU
               for s, uz in ic_seritler.items()):
            tasma_suresi += 1

    # Simulasyon bittiginde hala aga girememis araclar
    giremeyenler = [a for a in traci.simulation.getPendingVehicles()
                    if not a.startswith("engel")]
    traci.close()

    # Her aracin gecikmesi ve bekleme suresi; arac kaza yolunu kullaniyor mu?
    araclar = []   # (gecikme, bekleme, dogrudan_etkilenen)
    for ti in ET.parse(tripinfo).getroot().iter("tripinfo"):
        arac = ti.get("id")
        if arac.startswith("engel"):
            continue                      # engel araclari olcume katilmaz
        giris_bekleme = float(ti.get("departDelay"))
        araclar.append((float(ti.get("timeLoss")) + giris_bekleme,
                        float(ti.get("waitingTime")) + giris_bekleme,
                        arac.rsplit(".", 1)[0] in kaza_akislari))
    for arac in giremeyenler:
        bekleme = SURE - yuklenme_zamani.get(arac, SURE)
        araclar.append((bekleme, bekleme, arac.rsplit(".", 1)[0] in kaza_akislari))
    shutil.rmtree(gecici, ignore_errors=True)   # gecici dosyalari sil

    def ortalama(x):
        return sum(x) / len(x) if x else 0.0

    # (1) Tum araclar: formdaki tanim. Kritiklik puani r = min(1 - m_i / theta_i)
    d = ortalama([g for g, _, _ in araclar])
    w = max((b for _, b, _ in araclar), default=0.0)
    q = max_kuyruk
    r, neden = kritiklik(d, q, L, w)

    # (2) Dolayli etki: kazanin kapattigi yoldan gecmeyen araclar ve
    #     kaza yolu disindaki kuyruklar. Kaza yoksa (1) ile aynidir.
    dolayli = [(g, b) for g, b, etk in araclar if not etk]
    d2 = ortalama([g for g, _ in dolayli])
    w2 = max((b for _, b in dolayli), default=0.0)
    q2 = max_kuyruk_dolayli if kaza_suresi > 0 else max_kuyruk
    r2, neden2 = kritiklik(d2, q2, L, w2)

    return {
        "ana_talep": ana_talep, "yan_talep": yan_talep,
        "sol_oran": sol_oran, "sag_oran": sag_oran,
        "kaza_suresi": kaza_suresi, "kaza_konumu": kaza_konumu,
        "kaza_serit": kaza_serit, "serit_kapali": serit_kapali,
        "ag": ag, "tikama_orani": tikama_orani, "kontrol": kontrol, "seed": seed,
        "gecikme": round(d, 2), "max_kuyruk": round(q, 1),
        "max_bekleme": round(w, 1), "kuyruk_esigi": round(L, 1),
        "giremeyen": len(giremeyenler), "arac_sayisi": len(araclar),
        "tasma_suresi": tasma_suresi,
        "kritiklik": round(r, 3), "neden": neden, "basarisiz": r < 0,
        # Dolayli etki (kaza yolunu kullanmayan araclar)
        "dogrudan_etkilenen": len(araclar) - len(dolayli),
        "gecikme_dolayli": round(d2, 2), "max_kuyruk_dolayli": round(q2, 1),
        "max_bekleme_dolayli": round(w2, 1),
        "kritiklik_dolayli": round(r2, 3), "neden_dolayli": neden2,
        "basarisiz_dolayli": r2 < 0,
    }


def senaryo_degerlendir(ana_talep, yan_talep, sol_oran, sag_oran,
                        kontrol, seedler=(1, 2, 3, 4, 5), **olay):
    """
    Ayni senaryoyu birden fazla seed ile calistirir (Adim 5).
    olay: kaza_suresi, kaza_konumu, kaza_serit, serit_kapali, ag, tikama_orani
    """
    kosular = [tek_kosu(ana_talep, yan_talep, sol_oran, sag_oran, kontrol, s, **olay)
               for s in seedler]
    basarisiz_oran = sum(k["basarisiz"] for k in kosular) / len(kosular)
    ozet = {
        "ana_talep": ana_talep, "yan_talep": yan_talep,
        "sol_oran": sol_oran, "sag_oran": sag_oran, "kontrol": kontrol,
        **{k: kosular[0][k] for k in ("kaza_suresi", "kaza_konumu",
                                      "kaza_serit", "serit_kapali", "ag",
                                      "tikama_orani")},
        "tekrar": len(kosular),
        "ort_gecikme": round(sum(k["gecikme"] for k in kosular) / len(kosular), 2),
        "ort_kritiklik": round(sum(k["kritiklik"] for k in kosular) / len(kosular), 3),
        "ort_tasma_suresi": round(sum(k["tasma_suresi"] for k in kosular) / len(kosular), 1),
        "basarisiz_oran": basarisiz_oran,
        "basarisiz": basarisiz_oran >= 0.5,
    }
    # Dolayli etki ozeti
    n = len(kosular)
    oran2 = sum(k["basarisiz_dolayli"] for k in kosular) / n
    ozet.update({
        "ort_gecikme_dolayli": round(sum(k["gecikme_dolayli"] for k in kosular) / n, 2),
        "ort_kritiklik_dolayli": round(sum(k["kritiklik_dolayli"] for k in kosular) / n, 3),
        "basarisiz_oran_dolayli": oran2,
        "basarisiz_dolayli": oran2 >= 0.5,
    })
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
