"""30 sentetik transkripti üretir: data/transcripts/S001.json ... S030.json ve ozet.csv

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\uret_transkriptler.py
"""
import csv
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.tools import hesaplama as h  # noqa: E402
from src.veri.transkript_uretici import veri_kumesi_uret  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mufredat = json.loads((KOK / "data/processed/mufredat.json").read_text(encoding="utf-8"))
    klasor = KOK / "data/transcripts"
    for eski in klasor.glob("S[0-9][0-9][0-9].json"):
        eski.unlink()

    ozet = []
    for t in veri_kumesi_uret(mufredat):
        (klasor / f"{t['ogrenci_id']}.json").write_text(
            json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
        mez = h.mezuniyet_kontrol(t, mufredat)
        bd = h.basarisiz_dersler(t, mufredat)
        ozet.append({
            "ogrenci_id": t["ogrenci_id"], "profil": t["profil"], "aciklama": t["aciklama"],
            "tamamlanan_yariyil": t["tamamlanan_yariyil"], "gano": mez["gano"],
            "tamamlanan_akts": mez["tamamlanan_akts"], "kalan_akts": mez["kalan_akts"],
            "basarisiz": " ".join(d["kod"] for d in bd["basarisiz_dersler"]),
            "kosullu_dc": len(bd["kosullu_gecilen_dersler"]),
            "mezun_olabilir": mez["mezun_olabilir"],
        })

    with open(klasor / "ozet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=ozet[0].keys())
        w.writeheader()
        w.writerows(ozet)

    for o in ozet:
        print(f"{o['ogrenci_id']} {o['profil']:17} yy={o['tamamlanan_yariyil']:<2} GANO={o['gano']:.2f} "
              f"AKTS={o['tamamlanan_akts']:>3} kalan={o['kalan_akts']:>3} mezun={'E' if o['mezun_olabilir'] else 'H'} "
              f"kalan_dersler=[{o['basarisiz']}]")


if __name__ == "__main__":
    main()
