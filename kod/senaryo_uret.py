"""
Senaryo uretici (Formdaki Adim 3)

Trafik talebi ve donus oranlarini parametre olarak alir,
SUMO'nun okuyacagi arac akisi dosyasini (.rou.xml) otomatik uretir.
"""

from pathlib import Path

# Kavsaga gelen her yol icin: (giris yolu, duz gidis, sola donus, saga donus)
HAREKETLER = {
    "W": ("W2C", "C2E", "C2N", "C2S"),   # batidan gelen (ana yol)
    "E": ("E2C", "C2W", "C2S", "C2N"),   # dogudan gelen (ana yol)
    "N": ("N2C", "C2S", "C2E", "C2W"),   # kuzeyden gelen (yan yol)
    "S": ("S2C", "C2N", "C2W", "C2E"),   # guneyden gelen (yan yol)
}
ANA_YOL = ["W", "E"]
YAN_YOL = ["N", "S"]

SURE = 3600  # simulasyon suresi (sn)

ARAC_TIPI = ('<vType id="arac" length="5" minGap="2.5" maxSpeed="13.89" '
             'accel="2.6" decel="4.5" sigma="0.5"')


def arac_tipleri(tikama_orani):
    """
    Arac tipi tanimlari ve akislarda kullanilacak tip adi.

    tikama_orani: kavsagi tikayan surucu orani (0-1). Bu suruculer, kavsagin
    obur tarafinda yer olmasa bile yesilde kavsaga girer ve ortada kalabilir
    (SUMO: jmIgnoreKeepClearTime=0). 0 ise tum suruculer kavsagi bos birakir.
    """
    if tikama_orani <= 0:
        return [f"    {ARAC_TIPI}/>"], "arac"
    return [
        '    <vTypeDistribution id="suruculer">',
        f'        {ARAC_TIPI} probability="{1 - tikama_orani:.4f}"/>',
        f'        {ARAC_TIPI.replace(chr(34) + "arac" + chr(34), chr(34) + "arac_tikayan" + chr(34))} '
        f'jmIgnoreKeepClearTime="0" color="255,140,0" probability="{tikama_orani:.4f}"/>',
        '    </vTypeDistribution>',
    ], "suruculer"


def senaryo_uret(ana_talep, yan_talep, sol_oran, sag_oran, dosya, tikama_orani=0):
    """
    ana_talep : ana yolun her yonunden saatte gelen arac sayisi
    yan_talep : yan yolun her yonunden saatte gelen arac sayisi
    sol_oran  : sola donen araclarin orani (0-1)
    sag_oran  : saga donen araclarin orani (0-1)
    dosya     : yazilacak .rou.xml dosyasinin yolu
    tikama_orani : kavsagi tikayan surucu orani (0-1)
    """
    if sol_oran + sag_oran > 1:
        raise ValueError("Sol + sag donus orani 1'i gecemez.")
    duz_oran = 1 - sol_oran - sag_oran

    tipler, tip = arac_tipleri(tikama_orani)
    satirlar = ["<routes>"] + tipler

    for yon, (giris, duz, sol, sag) in HAREKETLER.items():
        talep = ana_talep if yon in ANA_YOL else yan_talep
        for ad, cikis, oran in [("duz", duz, duz_oran),
                                ("sol", sol, sol_oran),
                                ("sag", sag, sag_oran)]:
            arac_saat = talep * oran
            if arac_saat <= 0:
                continue
            # Saniyede ortalama arac sayisi; exp(...) = rastgele (Poisson) gelis
            saniyede = arac_saat / 3600
            satirlar.append(
                f'    <flow id="{yon}_{ad}" type="{tip}" from="{giris}" to="{cikis}" '
                f'begin="0" end="{SURE}" period="exp({saniyede:.6f})" '
                f'departLane="best" departSpeed="max"/>'
            )

    satirlar.append("</routes>")
    Path(dosya).parent.mkdir(parents=True, exist_ok=True)
    Path(dosya).write_text("\n".join(satirlar), encoding="utf-8")
    return dosya


# ---------------------------------------------------------------------------
# Cok kavsakli ag: ana yol uzerinde A-B-C kavsaklari (koridor)
# ---------------------------------------------------------------------------
KORIDOR_ANA = ["W", "A", "B", "C", "E"]     # ana yol uzerindeki dugumler (batidan doguya)
KORIDOR_KAVSAKLAR = ["A", "B", "C"]


def _yol(dugumler):
    """Dugum listesini yol (edge) listesine cevirir: [W, A, B] -> [W2A, A2B]"""
    return [f"{a}2{b}" for a, b in zip(dugumler, dugumler[1:])]


def koridor_senaryo_uret(ana_talep, yan_talep, sol_oran, sag_oran, dosya, tikama_orani=0):
    """
    Uc kavsakli koridor icin arac akisi dosyasi uretir.

    Ana yol araclari (W'den doguya, E'den batiya) her kavsakta sol_oran
    olasilikla sola, sag_oran olasilikla saga donup yan yoldan cikar; kalanlar
    bir sonraki kavsaga devam eder. Boylece ana yol talebi kavsaktan kavsaga azalir.
    Yan yol araclari (her kavsakta kuzeyden ve guneyden yan_talep) ayni oranlarla
    doner; ana yola donenler koridorun sonuna kadar gider.
    """
    if sol_oran + sag_oran > 1:
        raise ValueError("Sol + sag donus orani 1'i gecemez.")
    duz_oran = 1 - sol_oran - sag_oran
    akislar = []   # (ad, yol listesi, arac/saat)

    # Ana yol: batidan doguya ve dogudan batiya
    for yon, sira, sol_ek, sag_ek in [("dogu", KORIDOR_ANA, "N", "S"),
                                      ("bati", KORIDOR_ANA[::-1], "S", "N")]:
        kalan = ana_talep
        for i, x in enumerate(sira[1:-1], start=1):
            gelen = _yol(sira[:i + 1])                    # kavsaga kadar olan yol
            akislar.append((f"ana_{yon}_{x}_sol", gelen + [f"{x}2{x}{sol_ek}"], kalan * sol_oran))
            akislar.append((f"ana_{yon}_{x}_sag", gelen + [f"{x}2{x}{sag_ek}"], kalan * sag_oran))
            kalan *= duz_oran
        akislar.append((f"ana_{yon}_duz", _yol(sira), kalan))

    # Yan yollar: her kavsakta kuzeyden (guneye giden) ve guneyden (kuzeye giden)
    for x in KORIDOR_KAVSAKLAR:
        i = KORIDOR_ANA.index(x)
        doguya = _yol(KORIDOR_ANA[i:])                    # x'ten E'ye
        batiya = _yol(KORIDOR_ANA[:i + 1][::-1])          # x'ten W'ye
        for gelis, karsi, sol_yol, sag_yol in [("N", "S", doguya, batiya),
                                               ("S", "N", batiya, doguya)]:
            giris = f"{x}{gelis}2{x}"
            akislar.append((f"yan_{x}{gelis}_duz", [giris, f"{x}2{x}{karsi}"], yan_talep * duz_oran))
            akislar.append((f"yan_{x}{gelis}_sol", [giris] + sol_yol, yan_talep * sol_oran))
            akislar.append((f"yan_{x}{gelis}_sag", [giris] + sag_yol, yan_talep * sag_oran))

    tipler, tip = arac_tipleri(tikama_orani)
    satirlar = ["<routes>"] + tipler
    for ad, yollar, arac_saat in akislar:
        if arac_saat <= 0:
            continue
        satirlar.append(f'    <route id="r_{ad}" edges="{" ".join(yollar)}"/>')
        satirlar.append(
            f'    <flow id="{ad}" type="{tip}" route="r_{ad}" begin="0" end="{SURE}" '
            f'period="exp({arac_saat / 3600:.6f})" departLane="best" departSpeed="max"/>')
    satirlar.append("</routes>")
    Path(dosya).parent.mkdir(parents=True, exist_ok=True)
    Path(dosya).write_text("\n".join(satirlar), encoding="utf-8")
    return dosya


if __name__ == "__main__":
    # Deneme: ana yol 500, yan yol 200 arac/saat, %10 sol, %10 sag
    proje = Path(__file__).resolve().parent.parent
    cikti = proje / "senaryolar" / "deneme.rou.xml"
    senaryo_uret(500, 200, 0.10, 0.10, cikti)
    print("Senaryo dosyasi olusturuldu:", cikti)
