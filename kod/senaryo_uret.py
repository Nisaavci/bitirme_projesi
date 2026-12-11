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


def senaryo_uret(ana_talep, yan_talep, sol_oran, sag_oran, dosya):
    """
    ana_talep : ana yolun her yonunden saatte gelen arac sayisi
    yan_talep : yan yolun her yonunden saatte gelen arac sayisi
    sol_oran  : sola donen araclarin orani (0-1)
    sag_oran  : saga donen araclarin orani (0-1)
    dosya     : yazilacak .rou.xml dosyasinin yolu
    """
    if sol_oran + sag_oran > 1:
        raise ValueError("Sol + sag donus orani 1'i gecemez.")
    duz_oran = 1 - sol_oran - sag_oran

    satirlar = [
        "<routes>",
        '    <vType id="arac" length="5" minGap="2.5" maxSpeed="13.89" '
        'accel="2.6" decel="4.5" sigma="0.5"/>',
    ]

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
                f'    <flow id="{yon}_{ad}" type="arac" from="{giris}" to="{cikis}" '
                f'begin="0" end="{SURE}" period="exp({saniyede:.6f})" '
                f'departLane="best" departSpeed="max"/>'
            )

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