"""Uygulamadaki "Transkript yükle" ekranı için hazır örnek öğrenciler (tanıtımda yeni öğrenci eklemek için).

Her senaryo müfredattaki gerçek ders kodlarından ve sentetik notlardan oluşur; gerçek kişiye ait değildir.
Son sınıf senaryoları, mezun olabilen sentetik öğrenci S025'in derslerinden türetilir.
"""
import json

from src.tools.arac_tanimlari import TRANSKRIPT_KLASORU

# Notlar döngüyle dağıtılır; böylece her senaryo her çağrıda aynı transkripti üretir.
IYI = ["AA", "BA", "BB", "BA", "AA", "CB", "BB"]
ORTA = ["CB", "CC", "BB", "CC", "CB", "BA", "CC"]
ZAYIF = ["DC", "DD", "CC", "DC", "DD", "CB", "DC"]


def _yariyil_dersleri(mufredat: dict, yariyillar: range, notlar: list[str], ozel: dict | None = None) -> list[dict]:
    """Verilen yarıyılların zorunlu derslerini, harf notlarını sırayla atayarak transkript satırına çevirir."""
    ozel = ozel or {}
    satirlar, i = [], 0
    for yy in yariyillar:
        for d in (x for x in mufredat["dersler"] if x.get("yariyil") == yy and x["tur"] == "zorunlu"):
            satirlar.append({"kod": d["kod"], "yariyil": yy, "donem": "guz" if yy % 2 else "bahar",
                             "harf": ozel.get(d["kod"], notlar[i % len(notlar)])})
            i += 1
    return satirlar


def _son_sinif(degisiklik: dict | None = None) -> list[dict]:
    t = json.loads((TRANSKRIPT_KLASORU / "S025.json").read_text(encoding="utf-8"))
    degisiklik = degisiklik or {}
    return [{"kod": d["kod"], "yariyil": d["yariyil"], "donem": d["donem"],
             "harf": degisiklik.get(d["kod"], d["harf"])} for d in t["dersler"]]


def ornek_senaryolar(mufredat: dict) -> list[dict]:
    return [
        {"id": "yeni", "baslik": "Yeni başlayan öğrenci",
         "aciklama": "1. yarıyılı bitirmiş, bütün derslerini iyi notlarla geçmiş.",
         "ikon": "school", "tamamlanan_yariyil": 1,
         "dersler": _yariyil_dersleri(mufredat, range(1, 2), IYI)},
        {"id": "matematik", "baslik": "Matematik I'den kalan öğrenci",
         "aciklama": "1. sınıfı bitirmiş; Matematik I (FF) ve Fizik I'den (FD) kalmış. Ön koşul ve tekrar "
                     "dersleri için iyi bir örnek.",
         "ikon": "replay", "tamamlanan_yariyil": 2,
         "dersler": _yariyil_dersleri(mufredat, range(1, 3), ORTA, {"MAT195": "FF", "FIZ195": "FD"})},
        {"id": "gano", "baslik": "Ortalaması düşük 2. sınıf öğrencisi",
         "aciklama": "2. sınıfı bitirmiş, notları çoğunlukla DC/DD; GANO 2,00'nin altında.",
         "ikon": "trending_down", "tamamlanan_yariyil": 4,
         "dersler": _yariyil_dersleri(mufredat, range(1, 5), ZAYIF)},
        {"id": "son_ders", "baslik": "Mezuniyete tek ders kalan öğrenci",
         "aciklama": "8 yarıyılı bitirmiş; yalnızca Bitirme Projesi II'den (FF) kalmış.",
         "ikon": "flag", "tamamlanan_yariyil": 8,
         "dersler": _son_sinif({"BSM488": "FF"})},
        {"id": "mezun", "baslik": "Mezun olabilecek öğrenci",
         "aciklama": "8 yarıyılı bitirmiş; bütün zorunlu ve seçmeli dersleri, 240 AKTS ve GANO koşulu tamam.",
         "ikon": "verified", "tamamlanan_yariyil": 8,
         "dersler": _son_sinif()},
    ]
