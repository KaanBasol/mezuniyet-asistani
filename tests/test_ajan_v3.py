"""Uygulama yönergesi v3'ün yardımcıları (dil modeli gerektirmez)."""
from src.agent.ajan import arac_adini_duzelt, karar_kurali, karar_kurali_v3


def test_arac_adi_duzeltme():
    assert arac_adini_duzelt("mezun_kontrol") == "mezuniyet_kontrol"
    assert arac_adini_duzelt("gno_hesapla") is None  # zaten geçerli
    assert arac_adini_duzelt("yok") is None
    assert arac_adini_duzelt("hava_durumu") is None  # benzeri yok: düzeltilmez


def test_mezun_olabilen_ogrenciye_gerekce_verilir():
    sonuc = {"mezun_olabilir": True, "nedenler": [], "gano": 3.25, "tamamlanan_akts": 240}
    k = karar_kurali_v3("mezuniyet_kontrol", sonuc)
    assert "Evet, mezun olabilirsiniz" in k and "240 AKTS" in k and "3,25" in k


def test_gano_karar_cumlesi_ve_yariyil_ayrimi():
    assert "(GANO) 3,25" in karar_kurali_v3("gno_hesapla", {"tur": "GANO", "ortalama": 3.25})
    k = karar_kurali_v3("gno_hesapla", {"tur": "2. yarıyıl ortalaması", "ortalama": 2.85})
    assert "2,85" in k and "genel ortalama değil" in k


def test_basarisiz_ders_yoksa_uydurulmaz_ve_hata_durumu():
    assert "bulunmuyor" in karar_kurali_v3("basarisiz_dersler", {"basarisiz_dersler": []})
    assert "hesaplayamadığını" in karar_kurali_v3("mezun_kontrol", {"hata": "Bilinmeyen araç"})


def test_v2_kurali_degismedi():
    """Deney v2 ile yapıldı; v2 karar kuralı aynen kalmalı."""
    k = karar_kurali("mezuniyet_kontrol", {"mezun_olabilir": True})
    assert k.startswith("Araç sonucuna göre karar: EVET")


def test_v3_bos_parametre_ve_yeniden_deneme(monkeypatch):
    """v3: yariyil=false atılır; JSON cevap bir kez daha düz metin istenerek düzeltilir."""
    import src.agent.ajan as ajan
    cikti = iter(['{"arac": "gno_hesapla", "parametreler": {"ogrenci_id": "S025", "yariyil": false}}',
                  '{"cevap": "3.25"}', "Genel not ortalamanız (GANO) 3,25."])
    monkeypatch.setattr(ajan, "_sohbet", lambda *a, **k: (next(cikti), {"sure_sn": 0.1}))
    k = ajan.cevapla("lfm3:1.7b", "Genel not ortalamam kaç?", "S025", [], ogrenci_sabit=True, yonerge="v3")
    assert k["parametreler"] == {"ogrenci_id": "S025"} and k["arac_sonucu"]["ortalama"] == 3.25
    assert k["yeniden_denemeler"] == ["cevap_adimi"] and k["cevap"].startswith("Genel not ortalamanız")


def test_v2_yeniden_denemez(monkeypatch):
    import src.agent.ajan as ajan
    cikti = iter(['{"arac": "gno_hesapla", "parametreler": {"ogrenci_id": "S025"}}', '{"cevap": "3.25"}'])
    monkeypatch.setattr(ajan, "_sohbet", lambda *a, **k: (next(cikti), {"sure_sn": 0.1}))
    k = ajan.cevapla("lfm3:1.7b", "GANO?", "S025", [])
    assert k["yeniden_denemeler"] == [] and k["cevap"] == '{"cevap": "3.25"}'
