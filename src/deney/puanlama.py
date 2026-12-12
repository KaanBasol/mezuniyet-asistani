"""Deney çıktılarının puanlanması (TÜBİTAK formu, bölüm 2.5).

Ölçütler:
  * arac_dogru          : model beklenen fonksiyonu seçti mi
  * parametre_dogru     : beklenen parametreleri doğru gönderdi mi
  * arac_cagirma_basari : ikisi birden (doğru fonksiyon + doğru parametre)
  * kural_dogru         : nihai cevap, referans sonucun tüm olgularını içeriyor mu
  * madde_atfi          : cevapta gösterilen yönetmelik maddesi ilgili maddelerden biri mi (dogru/yanlis/yok)
Hata sınıfları: eksik_arac_cagirma, yanlis_arac, hatali_parametre, yanlis_sonuc_yorumlama, yanlis_kural
"""
import re


def _normalize_param(ad, deger):
    if ad in ("ogrenci_id", "ders_kodu") and isinstance(deger, str):
        return deger.strip().upper()
    if ad == "ders_kodlari":
        if isinstance(deger, str):
            deger = deger.split(",")
        return sorted({str(k).strip().upper() for k in deger}) if isinstance(deger, list) else deger
    if ad == "yariyil":
        try:
            return int(deger)
        except (TypeError, ValueError):
            return deger
    return deger


def parametreler_dogru(beklenen: dict, gelen: dict) -> bool:
    """Beklenen her parametre doğru değerle gelmeli; beklenmeyen fazladan bir 'yariyil' GANO'yu değiştirir, hata sayılır."""
    if not isinstance(gelen, dict):
        return False
    for ad, deger in beklenen.items():
        if _normalize_param(ad, gelen.get(ad)) != _normalize_param(ad, deger):
            return False
    if "yariyil" in gelen and gelen["yariyil"] not in (None, "", 0) and "yariyil" not in beklenen:
        return False
    return True


def cevap_kontrolu(cevap: str, kontroller: list[dict], olumlu: str, olumsuz: str) -> tuple[bool, list[str]]:
    """Cevabın referans olguları içerip içermediğini denetler. Döner: (hepsi_tamam, başarısız_kontroller)."""
    metin = (cevap or "").lower()
    basarisiz = []
    for k in kontroller:
        if k["tur"] == "icerir":
            ok = re.search(k["desen"], cevap or "", re.IGNORECASE) is not None
        elif k["tur"] == "olumsuz":
            ok = re.search(olumsuz, metin) is not None
        elif k["tur"] == "olumlu":
            ok = re.search(olumlu, metin) is not None and re.search(olumsuz, metin) is None
        else:
            raise ValueError(k["tur"])
        if not ok:
            basarisiz.append(k["aciklama"])
    return not basarisiz, basarisiz


MADDE_ATFI = re.compile(r"madde\s*(\d+)", re.IGNORECASE)


def madde_atfi(cevap: str, ilgili_maddeler: list[str]) -> str:
    """Cevapta gösterilen yönetmelik maddelerini senaryonun ilgili maddeleriyle karşılaştırır.

    Döner: "dogru" (ilgili maddelerden en az biri gösterilmiş), "yanlis" (madde gösterilmiş ama hiçbiri
    ilgili değil) veya "yok" (hiç madde gösterilmemiş). Karşılaştırma madde numarası üzerinden yapılır.
    """
    gosterilen = set(MADDE_ATFI.findall(cevap or ""))
    if not gosterilen:
        return "yok"
    ilgili = {m.split(":")[1] for m in ilgili_maddeler}
    return "dogru" if gosterilen & ilgili else "yanlis"


def puanla(kayit: dict, senaryo: dict, olumlu: str, olumsuz: str) -> dict:
    arac_dogru = kayit["arac"] == senaryo["beklenen_arac"]
    param_dogru = arac_dogru and parametreler_dogru(senaryo["beklenen_parametreler"], kayit["parametreler"])
    kural_dogru, eksik_olgular = cevap_kontrolu(kayit["cevap"], senaryo["cevap_kontrolleri"], olumlu, olumsuz)
    atif = madde_atfi(kayit["cevap"], senaryo["ilgili_maddeler"])

    # Öncelik sırası: önce araç zinciri, sonra sonuç, en son dayanılan kural (TÜBİTAK formu 2.5)
    if kayit["ayristirma"] == "basarisiz" or kayit["arac"] in (None, "yok", "none", "null"):
        hata = "eksik_arac_cagirma"
    elif not arac_dogru:
        hata = "yanlis_arac"
    elif not param_dogru:
        hata = "hatali_parametre"
    elif not kural_dogru:
        hata = "yanlis_sonuc_yorumlama"
    elif atif == "yanlis":
        hata = "yanlis_kural"
    else:
        hata = None
    return {
        "arac_dogru": arac_dogru,
        "parametre_dogru": param_dogru,
        "arac_cagirma_basari": arac_dogru and param_dogru,
        "kural_dogru": kural_dogru,
        "eksik_olgular": eksik_olgular,
        "madde_atfi": atif,
        "hata_sinifi": hata,
    }
