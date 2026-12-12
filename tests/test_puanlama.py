"""Puanlama modülünün testleri."""
import json
from pathlib import Path

import pytest

from src.deney.puanlama import cevap_kontrolu, parametreler_dogru, puanla

KOK = Path(__file__).resolve().parent.parent
VERI = json.loads((KOK / "data/scenarios/senaryolar.json").read_text(encoding="utf-8"))
OLUMLU, OLUMSUZ = VERI["olumlu_deseni"], VERI["olumsuz_deseni"]
SNR = {s["id"]: s for s in VERI["senaryolar"]}


def kayit(arac, params, cevap, ayristirma="json"):
    return {"arac": arac, "parametreler": params, "cevap": cevap, "ayristirma": ayristirma}


def test_50_senaryo_5_kategori():
    from collections import Counter
    assert Counter(s["kategori"] for s in VERI["senaryolar"]).most_common()[-1][1] == 10
    assert len(VERI["senaryolar"]) == 50


@pytest.mark.parametrize("beklenen,gelen,sonuc", [
    ({"ogrenci_id": "S001"}, {"ogrenci_id": "s001"}, True),
    ({"ogrenci_id": "S001"}, {"ogrenci_id": "S002"}, False),
    ({"ogrenci_id": "S001", "ders_kodu": "BSM208"}, {"ogrenci_id": "S001", "ders_kodu": "bsm208 "}, True),
    ({"ogrenci_id": "S001", "ders_kodlari": ["A1", "B2"]}, {"ogrenci_id": "S001", "ders_kodlari": "b2, a1"}, True),
    ({"ogrenci_id": "S001", "ders_kodlari": ["A1", "B2"]}, {"ogrenci_id": "S001", "ders_kodlari": ["A1"]}, False),
    ({"ogrenci_id": "S001"}, {"ogrenci_id": "S001", "yariyil": 3}, False),  # GANO yerine dönem ortalaması
    ({"ogrenci_id": "S001", "yariyil": 3}, {"ogrenci_id": "S001", "yariyil": "3"}, True),
])
def test_parametre_karsilastirma(beklenen, gelen, sonuc):
    assert parametreler_dogru(beklenen, gelen) is sonuc


def test_sayi_virgul_veya_nokta():
    k = SNR["SNR11"]["cevap_kontrolleri"]  # GANO 2.13
    assert cevap_kontrolu("Ortalamanız 2,13'tür.", k, OLUMLU, OLUMSUZ)[0]
    assert cevap_kontrolu("Ortalamanız 2.13.", k, OLUMLU, OLUMSUZ)[0]
    assert not cevap_kontrolu("Ortalamanız 2.31.", k, OLUMLU, OLUMSUZ)[0]


def test_olumsuz_cevap_ve_eksik_ders():
    k = SNR["SNR23"]["cevap_kontrolleri"]  # BSM208 alınamaz, BSM205 eksik
    assert cevap_kontrolu("Hayır, BSM205 dersinden başarısız olduğunuz için alamazsınız.", k, OLUMLU, OLUMSUZ)[0]
    assert not cevap_kontrolu("Evet, alabilirsiniz.", k, OLUMLU, OLUMSUZ)[0]


def test_olumlu_cevapta_olumsuz_ifade_olmamali():
    k = SNR["SNR31"]["cevap_kontrolleri"]  # mezun olabilir
    assert cevap_kontrolu("Evet, tüm koşulları sağladığınız için mezun olabilirsiniz.", k, OLUMLU, OLUMSUZ)[0]
    assert not cevap_kontrolu("Mezun olamazsınız.", k, OLUMLU, OLUMSUZ)[0]


def test_hata_siniflari():
    s = SNR["SNR23"]
    dogru_params = s["beklenen_parametreler"]
    iyi = "Hayır, BSM205 dersini geçmediğiniz için alamazsınız (Yönetmelik Madde 20)."
    assert puanla(kayit("on_kosul_kontrol", dogru_params, iyi), s, OLUMLU, OLUMSUZ)["hata_sinifi"] is None
    assert puanla(kayit(None, {}, "", "basarisiz"), s, OLUMLU, OLUMSUZ)["hata_sinifi"] == "eksik_arac_cagirma"
    assert puanla(kayit("gno_hesapla", {"ogrenci_id": "S021"}, iyi), s, OLUMLU, OLUMSUZ)["hata_sinifi"] == "yanlis_arac"
    assert puanla(kayit("on_kosul_kontrol", {"ogrenci_id": "S021", "ders_kodu": "BSM204"}, iyi),
                  s, OLUMLU, OLUMSUZ)["hata_sinifi"] == "hatali_parametre"
    assert puanla(kayit("on_kosul_kontrol", dogru_params, "Evet alabilirsiniz."),
                  s, OLUMLU, OLUMSUZ)["hata_sinifi"] == "yanlis_sonuc_yorumlama"


def test_madde_atfi_ve_yanlis_kural():
    from src.deney.puanlama import madde_atfi
    s = SNR["SNR23"]  # ilgili madde: yonetmelik:20
    assert madde_atfi("... (Yönetmelik Madde 20).", s["ilgili_maddeler"]) == "dogru"
    assert madde_atfi("... (Yönetmelik Madde 27).", s["ilgili_maddeler"]) == "yanlis"
    assert madde_atfi("Alamazsınız.", s["ilgili_maddeler"]) == "yok"
    cevap = "Hayır, BSM205 dersini geçmediğiniz için alamazsınız (Yönetmelik Madde 27)."
    p = puanla(kayit("on_kosul_kontrol", s["beklenen_parametreler"], cevap), s, OLUMLU, OLUMSUZ)
    assert p["kural_dogru"] and p["hata_sinifi"] == "yanlis_kural"


def test_referans_sonuclar_guncel():
    """Senaryo dosyasındaki doğru sonuçlar, araçların bugünkü çıktısıyla aynı olmalı."""
    from src.tools.arac_tanimlari import arac_cagir
    for s in VERI["senaryolar"]:
        assert arac_cagir(s["beklenen_arac"], dict(s["beklenen_parametreler"])) == s["dogru_sonuc"], s["id"]
