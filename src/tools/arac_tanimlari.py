"""Dil modeline sunulan araç tanımları ve güvenli çağırma katmanı.

Model yalnızca basit parametreler gönderir (öğrenci numarası, ders kodu). Transkript ve
müfredat bu katmanda yüklenir; böylece küçük modellerin uzun JSON yazması gerekmez.
Geçersiz çağrılar hesaplama yapılmadan hata olarak döndürülür (risk tablosu, madde 4).
"""
import json
from pathlib import Path

from . import hesaplama

KOK = Path(__file__).resolve().parents[2]
TRANSKRIPT_KLASORU = KOK / "data" / "transcripts"
MUFREDAT_DOSYASI = KOK / "data" / "processed" / "mufredat.json"

_OGRENCI = {"ogrenci_id": {"type": "string", "description": "Öğrenci numarası, örn. S000"}}

ARAC_TANIMLARI = [
    {"name": "gno_hesapla",
     "description": "Öğrencinin genel ağırlıklı not ortalamasını (GANO) veya belirli bir yarıyılın ortalamasını hesaplar.",
     "parameters": {"type": "object", "properties": {
         **_OGRENCI,
         "yariyil": {"type": "integer", "description": "İsteğe bağlı. Verilirse sadece o yarıyılın ortalaması hesaplanır."}},
         "required": ["ogrenci_id"]}},
    {"name": "akts_durumu",
     "description": "Öğrencinin tamamladığı AKTS'yi ve mezuniyet için kalan AKTS'yi hesaplar.",
     "parameters": {"type": "object", "properties": _OGRENCI, "required": ["ogrenci_id"]}},
    {"name": "basarisiz_dersler",
     "description": "Öğrencinin başarısız olduğu (DD, FD, FF, F1, F2) ve koşullu geçtiği (DC) dersleri ve tekrar dönemlerini listeler.",
     "parameters": {"type": "object", "properties": _OGRENCI, "required": ["ogrenci_id"]}},
    {"name": "on_kosul_kontrol",
     "description": "Öğrencinin bir dersi alabilmek için gereken ön koşul derslerini geçip geçmediğini kontrol eder.",
     "parameters": {"type": "object", "properties": {
         **_OGRENCI,
         "ders_kodu": {"type": "string", "description": "Kontrol edilecek dersin kodu, örn. BSM208"}},
         "required": ["ogrenci_id", "ders_kodu"]}},
    {"name": "mezuniyet_kontrol",
     "description": "Öğrencinin mezun olup olamayacağını kontrol eder: eksik zorunlu/seçmeli dersler, AKTS ve GANO.",
     "parameters": {"type": "object", "properties": _OGRENCI, "required": ["ogrenci_id"]}},
    {"name": "ders_yuku_kontrol",
     "description": "Öğrencinin gelecek dönem almak istediği ders listesinin AKTS sınırlarına, ön koşullara ve yönetmeliğe uygunluğunu kontrol eder.",
     "parameters": {"type": "object", "properties": {
         **_OGRENCI,
         "ders_kodlari": {"type": "array", "items": {"type": "string"},
                          "description": "Alınmak istenen derslerin kodları, örn. [\"BSM205\", \"BSM323\"]"}},
         "required": ["ogrenci_id", "ders_kodlari"]}},
]

_FONKSIYONLAR = {
    "gno_hesapla": lambda t, m, a: hesaplama.gno_hesapla(t, m, a.get("yariyil")),
    "akts_durumu": lambda t, m, a: hesaplama.akts_durumu(t, m),
    "basarisiz_dersler": lambda t, m, a: hesaplama.basarisiz_dersler(t, m),
    "on_kosul_kontrol": lambda t, m, a: hesaplama.on_kosul_kontrol(t, m, a["ders_kodu"]),
    "mezuniyet_kontrol": lambda t, m, a: hesaplama.mezuniyet_kontrol(t, m),
    "ders_yuku_kontrol": lambda t, m, a: hesaplama.ders_yuku_kontrol(t, m, a["ders_kodlari"]),
}


def ollama_formati() -> list[dict]:
    """Araç tanımlarını Ollama/OpenAI 'tools' biçimine çevirir."""
    return [{"type": "function", "function": t} for t in ARAC_TANIMLARI]


def mufredat_yukle() -> dict:
    return json.loads(MUFREDAT_DOSYASI.read_text(encoding="utf-8"))


def transkript_yukle(ogrenci_id: str) -> dict:
    ogrenci_id = str(ogrenci_id).strip().upper()
    for aday in (TRANSKRIPT_KLASORU / f"{ogrenci_id}.json", TRANSKRIPT_KLASORU / f"ornek_{ogrenci_id}.json"):
        if aday.exists():
            return json.loads(aday.read_text(encoding="utf-8"))
    raise hesaplama.AracHatasi(f"Öğrenci bulunamadı: {ogrenci_id}")


def arac_cagir(ad: str, argumanlar: dict) -> dict:
    """Aracı doğrulayıp çalıştırır. Hata durumunda {'hata': ..., 'hata_turu': ...} döner, istisna fırlatmaz."""
    tanim = next((t for t in ARAC_TANIMLARI if t["name"] == ad), None)
    if tanim is None:
        return {"hata": f"Bilinmeyen araç: {ad}", "hata_turu": "yanlis_arac"}
    if not isinstance(argumanlar, dict):
        return {"hata": "Parametreler bir nesne olmalı", "hata_turu": "hatali_parametre"}
    eksik = [p for p in tanim["parameters"]["required"] if p not in argumanlar]
    if eksik:
        return {"hata": f"Eksik parametre: {', '.join(eksik)}", "hata_turu": "hatali_parametre"}
    if ad == "ders_yuku_kontrol" and isinstance(argumanlar["ders_kodlari"], str):
        argumanlar = {**argumanlar, "ders_kodlari": [k.strip() for k in argumanlar["ders_kodlari"].split(",")]}
    try:
        transkript = transkript_yukle(argumanlar["ogrenci_id"])
        return _FONKSIYONLAR[ad](transkript, mufredat_yukle(), argumanlar)
    except (hesaplama.AracHatasi, KeyError, TypeError) as e:
        return {"hata": str(e), "hata_turu": "hatali_parametre"}
