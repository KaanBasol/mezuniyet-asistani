"""Kayıtlı deney çıktılarını, güncel senaryo dosyasındaki desenlerle yeniden puanlar.

Modeller yeniden çalıştırılmaz: yalnızca puanlama alanları güncellenir. Puanlayıcıda bir düzeltme
yapıldığında (ör. yeni olumsuzluk kalıbı) tüm sonuçlara aynı kural uygulanır.

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\yeniden_puanla.py
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.deney.puanlama import puanla  # noqa: E402

SONUC = KOK / "experiments/results/deney_sonuclari.jsonl"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    veri = json.loads((KOK / "data/scenarios/senaryolar.json").read_text(encoding="utf-8"))
    snr = {s["id"]: s for s in veri["senaryolar"]}
    kayitlar = [json.loads(s) for s in SONUC.read_text(encoding="utf-8").splitlines()]
    degisen = 0
    for k in kayitlar:
        yeni = puanla(k, snr[k["senaryo_id"]], veri["olumlu_deseni"], veri["olumsuz_deseni"])
        if any(k.get(a) != b for a, b in yeni.items()):
            degisen += 1
        k.update(yeni)
    SONUC.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8")
    print(f"{len(kayitlar)} kayıt yeniden puanlandı; {degisen} kaydın puanı değişti.")


if __name__ == "__main__":
    main()
