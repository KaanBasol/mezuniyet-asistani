"""Mobil uygulamadaki hazır soruların her modelle denenmesi (uygulama kabul kontrolü).

Uygulamanın Asistan ekranındaki 4 hazır soru, farklı profillerden 6 öğrenci için üç modele sorulur.
Cevaplar uygulamanın gösterdiği biçimde (api.main.cevap_sadelestir) kaydedilir ve Python araçlarının
doğru sonucuyla otomatik karşılaştırılır. Türkçe ve anlaşılırlık değerlendirmesi elle yapılır ve
experiments/results/uygulama_kontrolu.md dosyasına yazılır.

Çalıştırma: .\\.venv\\Scripts\\python.exe scripts\\uygulama_kontrolu.py
Çıktı:      experiments/results/uygulama_kontrolu.jsonl
"""
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK / "scripts"))

from api.main import MODELLER, cevap_sadelestir  # noqa: E402
from deney import serinlet  # noqa: E402  (ısınma molası: deneyle aynı kurallar)
from src.agent.ajan import cevapla  # noqa: E402
from src.rag.indeks import ara  # noqa: E402
from src.tools import hesaplama as h  # noqa: E402
from src.tools.arac_tanimlari import mufredat_yukle, transkript_yukle  # noqa: E402

CIKTI = KOK / "experiments/results/uygulama_kontrolu.jsonl"
OGRENCILER = ["S001", "S008", "S014", "S026", "S027", "S028"]  # farklı profiller
SORULAR = {
    "mezuniyet": "Mezun olabilir miyim?",
    "gano": "Genel not ortalamam kaç?",
    "basarisiz": "Hangi derslerden kaldım?",
    "kalan_akts": "Mezuniyete kaç AKTS kaldı?",
}
OLUMSUZ = re.compile(r"\b(hayır|olamaz|olamıyor|olamayacak|değil|eksik|yok)", re.IGNORECASE)


def sayi_var(metin, deger):
    """3.16 sayısı metinde "3.16" ya da "3,16" olarak, başka bir sayının parçası olmadan geçiyor mu?
    (ör. 0 aranırken "240" içindeki 0 sayılmaz)"""
    d = f"{deger:.2f}" if isinstance(deger, float) else str(deger)
    return any(re.search(rf"(?<![\d.,]){re.escape(x)}(?![\d]|[.,]\d)", metin) for x in {d, d.replace(".", ",")})


def dogru_mu(tur, cevap, t, m):
    """Cevabın araç sonucuyla uyumlu olup olmadığını basit kurallarla denetler (elle inceleme ön adımı)."""
    if tur == "mezuniyet":
        mez = h.mezuniyet_kontrol(t, m)["mezun_olabilir"]
        ilk = re.split(r"(?<=[.!?])\s", cevap.strip(), maxsplit=1)[0]  # karar ilk cümlede
        hayir = bool(re.search(r"\b(hayır|olamaz|olamıyor)", ilk, re.IGNORECASE))
        evet = bool(re.search(r"\b(evet|elbette|olabilir)", ilk, re.IGNORECASE)) and not hayir
        return (evet if mez else hayir), "mezun" if mez else "mezun değil"
    if tur == "gano":
        g = h.gno_hesapla(t, m)["ortalama"]
        return sayi_var(cevap, g), f"GANO {g:.2f}"
    if tur == "basarisiz":
        kodlar = [d["kod"] for d in h.basarisiz_dersler(t, m)["basarisiz_dersler"]]
        if not kodlar:
            return bool(OLUMSUZ.search(cevap)) and not re.search(r"[A-Z]{3}\d{3}", cevap), "başarısız ders yok"
        return all(k in cevap for k in kodlar), ", ".join(kodlar)
    if tur == "kalan_akts":
        k = h.mezuniyet_kontrol(t, m)["kalan_akts"]
        return sayi_var(cevap, k), f"{k} AKTS kaldı"
    raise ValueError(tur)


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
                    k = cevapla(model, soru, oid, parcalar, ogrenci_sabit=True)  # uygulamadaki gibi
                    cevap, cevap_uyarisi = cevap_sadelestir(k["cevap"])
                    dogru, beklenen = dogru_mu(tur, cevap, t, m)
                    kayit = {"model": model, "ogrenci_id": oid, "soru_turu": tur, "soru": soru,
                             "arac": k["arac"], "parametreler": k["parametreler"],
                             "arac_hatasi": isinstance(k["arac_sonucu"], dict) and "hata" in k["arac_sonucu"],
                             "duzeltilen_ogrenci_id": k["duzeltilen_ogrenci_id"],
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
