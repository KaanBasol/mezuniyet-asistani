"""Model çıktısı ayrıştırıcısının testleri (Ollama gerektirmez)."""
from src.agent.ajan import arac_cagrisini_ayristir as ayr


def test_temiz_json():
    r = ayr('{"arac": "mezuniyet_kontrol", "parametreler": {"ogrenci_id": "S001"}}')
    assert r == {"durum": "json", "arac": "mezuniyet_kontrol", "parametreler": {"ogrenci_id": "S001"}}


def test_kod_blogu_ve_aciklama_icinde_json():
    r = ayr('Tabii!\n```json\n{"arac": "gno_hesapla", "parametreler": {"ogrenci_id": "S002"}}\n```\nİyi günler')
    assert r["arac"] == "gno_hesapla" and r["parametreler"] == {"ogrenci_id": "S002"}


def test_ingilizce_anahtarlar():
    r = ayr('{"tool": "akts_durumu", "arguments": {"ogrenci_id": "S003"}}')
    assert r["arac"] == "akts_durumu" and r["parametreler"]["ogrenci_id"] == "S003"


def test_fonksiyon_cagrisi_ifadesi():
    r = ayr('[on_kosul_kontrol(ogrenci_id="S004", ders_kodu="BSM208")]')
    assert r == {"durum": "cagri_ifadesi", "arac": "on_kosul_kontrol",
                 "parametreler": {"ogrenci_id": "S004", "ders_kodu": "BSM208"}}


def test_liste_parametresi():
    r = ayr('{"arac": "ders_yuku_kontrol", "parametreler": {"ogrenci_id": "S005", "ders_kodlari": ["BSM205", "BSM323"]}}')
    assert r["parametreler"]["ders_kodlari"] == ["BSM205", "BSM323"]


def test_arac_yok():
    assert ayr('{"arac": "yok", "parametreler": {}}')["arac"] == "yok"


def test_ayristirilamayan_cikti():
    assert ayr("Mezun olabilirsiniz, ortalamanız yeterli.")["durum"] == "basarisiz"


def test_bozuk_json_sonra_gecerli_json():
    r = ayr('{arac: bozuk} sonra {"arac": "akts_durumu", "parametreler": {"ogrenci_id": "S006"}}')
    assert r["arac"] == "akts_durumu"
