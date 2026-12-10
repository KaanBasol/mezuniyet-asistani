"""Uçtan uca demo: 5 örnek soru x 3 model.

Her soru için yönetmelik parçaları bir kez getirilir ve üç modele AYNI parçalar verilir.
Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\demo.py            (3 model)
             .\\.venv\\Scripts\\python.exe scripts\\demo.py qwen2.5:1.5b
Sonuçlar: experiments/results/demo_sonuclari.json
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.agent.ajan import MODELLER, cevapla, model_bellegi  # noqa: E402
from src.rag.indeks import ara  # noqa: E402

# (kategori, öğrenci, soru, beklenen araç)
SORULAR = [
    ("Mezuniyet koşulları", "S028", "Bu dönem sonunda mezun olabilir miyim?", "mezuniyet_kontrol"),
    ("Ders ön koşulları", "S021", "Elektronik Devreler (BSM208) dersini alabilir miyim?", "on_kosul_kontrol"),
    ("GNO ve başarısız dersler", "S011", "Genel not ortalamam kaç?", "gno_hesapla"),
    ("GNO ve başarısız dersler", "S012", "Hangi derslerden kaldım ve bunları hangi dönem tekrar almalıyım?",
     "basarisiz_dersler"),
    ("AKTS ve ders yükü", "S012", "Gelecek dönem BSM323, CPE305, CPE309 ve BSM487 derslerini almak istiyorum, "
                                  "bu ders yükü uygun mu?", "ders_yuku_kontrol"),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    modeller = sys.argv[1:] or list(MODELLER.values())
    parcalar = {soru: ara(soru, 5) for _, _, soru, _ in SORULAR}
    kayitlar = []
    for model in modeller:
        print(f"\n{'=' * 90}\nMODEL: {model}\n{'=' * 90}")
        for kategori, ogrenci, soru, beklenen in SORULAR:
            k = cevapla(model, soru, ogrenci, parcalar[soru])
            k.update({"kategori": kategori, "beklenen_arac": beklenen,
                      "dogru_arac": k["arac"] == beklenen, "bellek_bayt": model_bellegi(model)})
            kayitlar.append(k)
            isaret = "✅" if k["dogru_arac"] and not k["hata_turu"] else "❌"
            print(f"\n{isaret} [{ogrenci}] {soru}")
            print(f"   araç: {k['arac']}({json.dumps(k['parametreler'], ensure_ascii=False)})"
                  f"  beklenen: {beklenen}  hata: {k['hata_turu'] or '-'}  ayrıştırma: {k['ayristirma']}")
            print(f"   süre: {k['sure_toplam_sn']:.1f} sn")
            print("   cevap: " + k["cevap"].replace("\n", "\n          ")[:700])
    cikti = KOK / "experiments/results/demo_sonuclari.json"
    cikti.write_text(json.dumps(kayitlar, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n{'=' * 90}\nÖZET (doğru araç + hatasız çağrı)")
    for model in modeller:
        mk = [k for k in kayitlar if k["model"] == model]
        dogru = sum(k["dogru_arac"] and not k["hata_turu"] for k in mk)
        print(f"  {model:15} {dogru}/{len(mk)}   ort. süre {sum(k['sure_toplam_sn'] for k in mk) / len(mk):.1f} sn")


if __name__ == "__main__":
    main()
