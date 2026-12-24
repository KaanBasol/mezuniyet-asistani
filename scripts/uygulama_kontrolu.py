"""Mobil uygulamadaki hazır soruların her modelle denenmesi (uygulama kabul kontrolü).

Uygulamanın Asistan ekranındaki 4 hazır soru, farklı profillerden 6 öğrenci için üç modele sorulur.
Cevaplar uygulamanın gösterdiği biçimde (api.main.cevap_sadelestir) kaydedilir ve Python araçlarının
doğru sonucuyla otomatik karşılaştırılır. Türkçe ve anlaşılırlık değerlendirmesi elle yapılır ve
experiments/results/uygulama_kontrolu.md dosyasına yazılır.

Çalıştırma: .\\.venv\\Scripts\\python.exe scripts\\uygulama_kontrolu.py [v2|v3]
Çıktı:      experiments/results/uygulama_kontrolu.jsonl (v2), uygulama_kontrolu_v3.jsonl (v3)
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK / "scripts"))

from api.main import MODELLER, cevap_sadelestir  # noqa: E402
from deney import serinlet  # noqa: E402  (ısınma molası: deneyle aynı kurallar)
from src.agent.ajan import cevapla  # noqa: E402
from src.deney.cevap_kontrolu import SORULAR, dogru_mu  # noqa: E402
from src.rag.indeks import ara  # noqa: E402
from src.tools.arac_tanimlari import mufredat_yukle, transkript_yukle  # noqa: E402

YONERGE = sys.argv[1] if len(sys.argv) > 1 else "v2"
CIKTI = KOK / ("experiments/results/uygulama_kontrolu.jsonl" if YONERGE == "v2"
               else f"experiments/results/uygulama_kontrolu_{YONERGE}.jsonl")
OGRENCILER = ["S001", "S008", "S014", "S026", "S027", "S028"]  # farklı profiller


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    m = mufredat_yukle()
    yapilan = {(k["model"], k["ogrenci_id"], k["soru_turu"])
               for k in map(json.loads, CIKTI.read_text(encoding="utf-8").splitlines())} if CIKTI.exists() else set()
    n = 0
    with CIKTI.open("a", encoding="utf-8") as f:
        for model in MODELLER:
            for oid in OGRENCILER:
                t = transkript_yukle(oid)
                for tur, soru in SORULAR.items():
                    if (model, oid, tur) in yapilan:
                        continue
                    parcalar = ara(soru, 5)
                    k = cevapla(model, soru, oid, parcalar, ogrenci_sabit=True, yonerge=YONERGE)  # uygulamadaki gibi
                    cevap, cevap_uyarisi = cevap_sadelestir(k["cevap"])
                    dogru, beklenen = dogru_mu(tur, cevap, t, m)
                    kayit = {"model": model, "ogrenci_id": oid, "soru_turu": tur, "soru": soru,
                             "arac": k["arac"], "parametreler": k["parametreler"],
                             "arac_hatasi": isinstance(k["arac_sonucu"], dict) and "hata" in k["arac_sonucu"],
                             "duzeltilen_ogrenci_id": k["duzeltilen_ogrenci_id"], "duzeltilen_arac": k.get("duzeltilen_arac"),
                             "yeniden_denemeler": k.get("yeniden_denemeler", []),
                             "yonerge": YONERGE,
                             "beklenen": beklenen, "otomatik_dogru": dogru, "cevap": cevap,
                             "cevap_uyarisi": cevap_uyarisi, "ham_cevap": k["cevap"],
                             "sure_sn": round(k["sure_toplam_sn"], 2)}
                    f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
                    f.flush()
                    n += 1
                    print(f"{model:13} {oid} {tur:10} {'✓' if dogru else '✗'} {k['arac']} | {cevap[:90]!r}")
                    serinlet(n)
    print("BİTTİ")


if __name__ == "__main__":
    main()
