"""Hazır sorulara verilen cevapların Python araçlarının doğru sonucuyla otomatik karşılaştırılması.

Uygulama kabul kontrolünde (scripts/uygulama_kontrolu.py) ve mobil uygulamanın model karşılaştırma
ekranında (api/main.py, /kontrol) aynı kurallar kullanılır. Kurallar basittir: kararın ilk cümlede
doğru verilmesi, doğru sayının (GANO, kalan AKTS) ya da başarısız ders kodlarının cevapta geçmesi.
Elle değerlendirmenin yerine geçmez; ön kontrol amaçlıdır.
"""
import re

from src.tools import hesaplama as h

SORULAR = {
    "mezuniyet": "Mezun olabilir miyim?",
    "gano": "Genel not ortalamam kaç?",
    "basarisiz": "Hangi derslerden kaldım?",
    "kalan_akts": "Mezuniyete kaç AKTS kaldı?",
}
SORU_TURU = {v: k for k, v in SORULAR.items()}
OLUMSUZ = re.compile(r"\b(hayır|olamaz|olamıyor|olamayacak|değil|eksik|yok)", re.IGNORECASE)


def sayi_var(metin: str, deger) -> bool:
    """3.16 sayısı metinde "3.16" ya da "3,16" olarak, başka bir sayının parçası olmadan geçiyor mu?
    (ör. 0 aranırken "240" içindeki 0 sayılmaz)"""
    d = f"{deger:.2f}" if isinstance(deger, float) else str(deger)
    return any(re.search(rf"(?<![\d.,]){re.escape(x)}(?![\d]|[.,]\d)", metin) for x in {d, d.replace(".", ",")})


def dogru_mu(tur: str, cevap: str, t: dict, m: dict) -> tuple[bool, str]:
    """Cevabın araç sonucuyla uyumlu olup olmadığını döndürür: (doğru mu, beklenen sonuç)."""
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
