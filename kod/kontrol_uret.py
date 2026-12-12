"""
Kontrol dosyasi uretici (Formdaki Adim 2)

Bir ag dosyasindaki (.net.xml) tum trafik isiklarinin faz yapisini okur ve
uc kontrol yontemi icin ayri kontrol dosyalari uretir. Boylece kavsak sayisi
ne olursa olsun kontrol dosyalarini elle yazmak gerekmez.

  sabit          : yesil 42 sn, sari 3 sn (netconvert'in urettigi program)
  aracalgilamali : yesil fazlar 10-60 sn arasinda, detektor bilgisine gore
  gecikme        : yesil fazlar 10-60 sn arasinda, biriken gecikmeye gore

Kullanim:  python kod\\kontrol_uret.py koridor
           -> ag\\koridor_kontrol_sabit.add.xml vb. dosyalari uretir
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
TIPLER = {"sabit": "static", "aracalgilamali": "actuated", "gecikme": "delay_based"}
MIN_YESIL, MAX_YESIL = 10, 60


def kontrol_uret(ag_adi):
    ag = PROJE / "ag" / f"{ag_adi}.net.xml"
    isiklar = ET.parse(ag).getroot().findall("tlLogic")
    dosyalar = []
    for ad, tip in TIPLER.items():
        satirlar = ["<additional>"]
        for tl in isiklar:
            satirlar.append(f'    <tlLogic id="{tl.get("id")}" type="{tip}" '
                            f'programID="{ad}" offset="0">')
            for faz in tl.findall("phase"):
                sure, durum = faz.get("duration"), faz.get("state")
                yesil = "G" in durum and "y" not in durum
                if tip != "static" and yesil:
                    satirlar.append(f'        <phase duration="{sure}" minDur="{MIN_YESIL}" '
                                    f'maxDur="{MAX_YESIL}" state="{durum}"/>')
                else:
                    satirlar.append(f'        <phase duration="{sure}" state="{durum}"/>')
            satirlar.append("    </tlLogic>")
        satirlar.append("</additional>")
        dosya = PROJE / "ag" / f"{ag_adi}_kontrol_{ad}.add.xml"
        dosya.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
        dosyalar.append(dosya)
        print("Olusturuldu:", dosya.name, f"({len(isiklar)} kavsak)")
    return dosyalar


if __name__ == "__main__":
    kontrol_uret(sys.argv[1] if len(sys.argv) > 1 else "koridor")
