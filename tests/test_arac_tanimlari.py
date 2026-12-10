"""Araç çağırma katmanının testleri: modelden gelebilecek hatalı çağrılar güvenle yakalanmalı."""
from src.tools.arac_tanimlari import ARAC_TANIMLARI, arac_cagir, ollama_formati


def test_her_tanimin_fonksiyonu_var():
    for t in ARAC_TANIMLARI:
        sonuc = arac_cagir(t["name"], {"ogrenci_id": "S000", "ders_kodu": "BSM208", "ders_kodlari": ["BSM205"]})
        assert "hata" not in sonuc, (t["name"], sonuc)


def test_ollama_formati():
    assert all(a["type"] == "function" and "name" in a["function"] for a in ollama_formati())


def test_dogru_cagri():
    assert arac_cagir("gno_hesapla", {"ogrenci_id": "S000"})["ortalama"] == 2.85


def test_ogrenci_id_kucuk_harf_kabul_edilir():
    assert arac_cagir("akts_durumu", {"ogrenci_id": "s000"})["tamamlanan_akts"] == 106


def test_bilinmeyen_arac():
    assert arac_cagir("ortalama_bul", {"ogrenci_id": "S000"})["hata_turu"] == "yanlis_arac"


def test_eksik_parametre():
    assert arac_cagir("on_kosul_kontrol", {"ogrenci_id": "S000"})["hata_turu"] == "hatali_parametre"


def test_bilinmeyen_ogrenci():
    assert arac_cagir("gno_hesapla", {"ogrenci_id": "S999"})["hata_turu"] == "hatali_parametre"


def test_bilinmeyen_ders_kodu():
    assert arac_cagir("on_kosul_kontrol", {"ogrenci_id": "S000", "ders_kodu": "ABC123"})["hata_turu"] == "hatali_parametre"


def test_ders_listesi_metin_olarak_gelirse_bolunur():
    sonuc = arac_cagir("ders_yuku_kontrol", {"ogrenci_id": "S000", "ders_kodlari": "BSM205, BSM323"})
    assert sonuc["toplam_akts"] == 11
