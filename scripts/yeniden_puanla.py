"""Kayıtlı deney çıktılarını, güncel senaryo dosyası ve puanlayıcıyla yeniden puanlar.

Modeller yeniden çalıştırılmaz: yalnızca puanlama alanları güncellenir. Puanlayıcıda bir düzeltme
yapıldığında (ör. yeni olumsuzluk kalıbı, madde atfı ölçütü) tüm sonuçlara aynı kural uygulanır.

Çalıştırma:
  .\\.venv\\Scripts\\python.exe scripts\\yeniden_puanla.py                       (güncel sonuçlar)
  .\\.venv\\Scripts\\python.exe scripts\\yeniden_puanla.py experiments\\results\\v1\\deney_sonuclari.jsonl
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.deney.puanlama import puanla  # noqa: E402

VARSAYILAN = KOK / "experiments/results/deney_sonuclari.jsonl"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sonuc = Path(sys.argv[1]) if len(sys.argv) > 1 else VARSAYILAN
    veri = json.loads((KOK / "data/scenarios/senaryolar.json").read_text(encoding="utf-8"))
    snr = {s["id"]: s for s in veri["senaryolar"]}
    kayitlar = [json.loads(s) for s in sonuc.read_text(encoding="utf-8").splitlines()]
    degisen = 0
    for k in kayitlar:
        yeni = puanla(k, snr[k["senaryo_id"]], veri["olumlu_deseni"], veri["olumsuz_deseni"])
        if any(k.get(a) != b for a, b in yeni.items()):
            degisen += 1
        k.update(yeni)
    sonuc.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8")
    print(f"{sonuc.name}: {len(kayitlar)} kayıt yeniden puanlandı; {degisen} kaydın puanı değişti.")


if __name__ == "__main__":
    main()
