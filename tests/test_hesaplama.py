"""Hesaplama araçlarının birim testleri.

Beklenen değerler elle hesaplanmıştır (hesap adımları yorumlarda).
Çalıştırma:  .\\.venv\\Scripts\\python.exe -m pytest -v
"""
import copy
import json
from pathlib import Path

import pytest

from src.tools.hesaplama import (AracHatasi, akts_durumu, basarisiz_dersler, ders_yuku_kontrol,
                                 gno_hesapla, mezuniyet_kontrol, on_kosul_kontrol)

KOK = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def mufredat():
    return json.loads((KOK / "data/processed/mufredat.json").read_text(encoding="utf-8"))


@pytest.fixture
def s000():
    return json.loads((KOK / "data/transcripts/ornek_S000.json").read_text(encoding="utf-8"))


def mezun_transkript(mufredat, harf="AA", isletme=False):
    """Tüm mezuniyet koşullarını sağlayan bir transkript üretir."""
    dersler = [{"kod": d["kod"], "yariyil": d["yariyil"], "donem": "guz" if d["yariyil"] % 2 else "bahar",
                "harf": harf} for d in mufredat["dersler"] if d["tur"] == "zorunlu"]
    havuz = lambda g: [d["kod"] for d in mufredat["dersler"] if d["secmeli_grup"] == g]
    secim = {"teknik_a_guz": (2, 5), "sosyal_guz": (1, 5), "teknik_a_bahar": (2, 6), "sosyal_bahar": (1, 6)}
    for grup, (n, yy) in secim.items():
        dersler += [{"kod": k, "yariyil": yy, "donem": "guz" if yy == 5 else "bahar", "harf": harf}
                    for k in havuz(grup)[:n]]
    n_b = 4 if isletme else 8
    dersler += [{"kod": k, "yariyil": 7 if i < 4 else 8, "donem": "guz" if i < 4 else "bahar", "harf": harf}
                for i, k in enumerate(havuz("teknik_b")[:n_b])]
    if isletme:
        dersler.append({"kod": "BSM400", "yariyil": 8, "donem": "bahar", "harf": harf})
    return {"ogrenci_id": "T", "tamamlanan_yariyil": 8, "dersler": dersler}


# ------------------------------------------------------------------ GNO

def test_gano_ornek_ogrenci(s000, mufredat):
    # Son notlarla 111 AKTS, 316.5 ağırlıklı puan -> 316.5 / 111 = 2.8513... -> 2.85
    # (MAT195'in 1. yarıyıldaki FF notu yerine 3. yarıyıldaki CC notu sayılır)
    sonuc = gno_hesapla(s000, mufredat)
    assert sonuc["ortalama"] == 2.85
    assert sonuc["hesaba_katilan_akts"] == 111


def test_yariyil_ortalamasi_tekrar_oncesi_notu_icerir(s000, mufredat):
    # 1. yarıyıl: 30 AKTS, 77.5 puan (MAT195 FF dahil) -> 2.5833 -> 2.58
    assert gno_hesapla(s000, mufredat, yariyil=1)["ortalama"] == 2.58


def test_yuvarlama_yukari_yapilir():
    # 2 AKTS AA (8) + 6 AKTS DC (9) = 17 / 8 = 2.125 -> Madde 26: 2.13 (float round() 2.12 verirdi)
    mini = {"dersler": [{"kod": "X1", "akts": 2}, {"kod": "X2", "akts": 6}]}
    t = {"dersler": [{"kod": "X1", "yariyil": 1, "donem": "guz", "harf": "AA"},
                     {"kod": "X2", "yariyil": 1, "donem": "guz", "harf": "DC"}]}
    assert gno_hesapla(t, mini)["ortalama"] == 2.13


def test_gecersiz_harf_notu_hata_verir(s000, mufredat):
    s000["dersler"][0]["harf"] = "XY"
    with pytest.raises(AracHatasi):
        gno_hesapla(s000, mufredat)


# ------------------------------------------------------------------ AKTS ve başarısız dersler

def test_akts_durumu(s000, mufredat):
    # 111 AKTS'den BSM205 (DD, 5 AKTS) çıkar -> 106; DC (CEC118) tamamlanmış sayılır
    sonuc = akts_durumu(s000, mufredat)
    assert sonuc["tamamlanan_akts"] == 106
    assert sonuc["kalan_akts"] == 134


def test_basarisiz_ve_kosullu_dersler(s000, mufredat):
    sonuc = basarisiz_dersler(s000, mufredat)
    assert [d["kod"] for d in sonuc["basarisiz_dersler"]] == ["BSM205"]
    assert sonuc["basarisiz_dersler"][0]["tekrar_donemi"] == "güz"
    assert [d["kod"] for d in sonuc["kosullu_gecilen_dersler"]] == ["CEC118"]
    assert sonuc["dc_tekrari_gerekli"] is False  # GANO 2.85 >= 2.00


def test_tekrarla_gecilen_ders_basarisiz_sayilmaz(s000, mufredat):
    kodlar = [d["kod"] for d in basarisiz_dersler(s000, mufredat)["basarisiz_dersler"]]
    assert "MAT195" not in kodlar


# ------------------------------------------------------------------ ön koşul

def test_on_kosul_saglanmiyor(s000, mufredat):
    sonuc = on_kosul_kontrol(s000, mufredat, "BSM208")
    assert sonuc["alinabilir"] is False
    assert sonuc["eksik_on_kosullar"] == [{"kod": "BSM205", "ad": "Devre Analizi", "durum": "DD"}]


def test_on_kosul_tekrarla_saglanir(s000, mufredat):
    assert on_kosul_kontrol(s000, mufredat, "MAT289")["alinabilir"] is True


def test_on_kosulsuz_ders_ve_kucuk_harf_kod(s000, mufredat):
    assert on_kosul_kontrol(s000, mufredat, "bsm323")["alinabilir"] is True


def test_bitirme_projesi_on_kosulu(s000, mufredat):
    eksik = {e["kod"] for e in on_kosul_kontrol(s000, mufredat, "BSM487")["eksik_on_kosullar"]}
    assert eksik == {"BSM205", "BSM208", "MAT289"}


def test_bilinmeyen_ders_kodu_hata_verir(s000, mufredat):
    with pytest.raises(AracHatasi):
        on_kosul_kontrol(s000, mufredat, "XYZ999")


# ------------------------------------------------------------------ mezuniyet

def test_ornek_ogrenci_mezun_olamaz(s000, mufredat):
    sonuc = mezuniyet_kontrol(s000, mufredat)
    assert sonuc["mezun_olabilir"] is False
    assert len(sonuc["eksik_zorunlu_dersler"]) == 16  # 41 zorunlu dersten 25'i geçildi
    assert sonuc["kalan_akts"] == 134


def test_tum_kosullari_saglayan_mezun_olur(mufredat):
    sonuc = mezuniyet_kontrol(mezun_transkript(mufredat), mufredat)
    assert sonuc["mezun_olabilir"] is True, sonuc["nedenler"]
    assert sonuc["tamamlanan_akts"] == 240
    assert sonuc["gano"] == 4.0


def test_isletmede_mesleki_egitim_secenegi(mufredat):
    sonuc = mezuniyet_kontrol(mezun_transkript(mufredat, isletme=True), mufredat)
    assert sonuc["mezun_olabilir"] is True, sonuc["nedenler"]
    assert sonuc["tamamlanan_akts"] == 240


def test_gano_2nin_altinda_mezun_olamaz(mufredat):
    t = mezun_transkript(mufredat, harf="DC")  # tüm dersler koşullu geçer, GANO 1.50
    sonuc = mezuniyet_kontrol(t, mufredat)
    assert sonuc["mezun_olabilir"] is False
    assert sonuc["nedenler"] == ["GANO 1.50; mezuniyet için en az 2.00 olmalı"]
    assert basarisiz_dersler(t, mufredat)["dc_tekrari_gerekli"] is True


def test_eksik_teknik_secmeli(mufredat):
    t = mezun_transkript(mufredat)
    t["dersler"] = [d for d in t["dersler"] if d["kod"] != "BSM404"]
    sonuc = mezuniyet_kontrol(t, mufredat)
    assert sonuc["mezun_olabilir"] is False
    assert sonuc["eksik_secmeli_gruplari"][0]["grup"] == "teknik_b"
    assert sonuc["eksik_secmeli_gruplari"][0]["eksik"] == 1


# ------------------------------------------------------------------ ders yükü

def test_uygun_ders_plani(s000, mufredat):
    # 5+4+6+6+3+3+4 = 31 AKTS
    plan = ["BSM205", "MAT289", "BSM323", "CPE305", "CEC315", "BSM385", "CPE309"]
    sonuc = ders_yuku_kontrol(s000, mufredat, plan)
    assert sonuc["uygun"] is True, sonuc["sorunlar"]
    assert sonuc["toplam_akts"] == 31
    assert sonuc["uyarilar"] == []


def test_az_akts_uyari_verir(s000, mufredat):
    sonuc = ders_yuku_kontrol(s000, mufredat, ["BSM205", "MAT289", "BSM323", "CPE305", "CEC315", "BSM385"])
    assert sonuc["uygun"] is True
    assert any("en az 30" in u for u in sonuc["uyarilar"])


def test_ust_sinir_asilamaz(s000, mufredat):
    plan = ["BSM205", "MAT289", "BSM323", "CPE305", "CEC315", "BSM385", "OMD305",
            "CPE309", "CPE311", "CPE313", "MSD301"]  # 5+4+6+6+3+3+2+4+4+4+2 = 43
    sonuc = ders_yuku_kontrol(s000, mufredat, plan)
    assert sonuc["uygun"] is False
    assert any("üst sınır 40" in s for s in sonuc["sorunlar"])


def test_ust_yariyil_dersi_gano_3_altinda_alinamaz(s000, mufredat):
    sonuc = ders_yuku_kontrol(s000, mufredat, ["BSM205", "MAT289", "BSM323", "CPE305", "BSM304"])
    assert sonuc["uygun"] is False
    assert any("BSM304 üst yarıyıl" in s for s in sonuc["sorunlar"])


def test_gecilmis_ders_tekrar_alinamaz(s000, mufredat):
    sonuc = ders_yuku_kontrol(s000, mufredat, ["CPE207", "BSM323"])
    assert any("CPE207 zaten BA" in s for s in sonuc["sorunlar"])


def test_basarisiz_ders_listede_yoksa_uyari(s000, mufredat):
    sonuc = ders_yuku_kontrol(s000, mufredat, ["MAT289", "BSM323", "CPE305", "CEC315", "BSM385",
                                               "OMD305", "CPE309", "CPE311"])
    assert any("BSM205" in u for u in sonuc["uyarilar"])


def test_ilk_yariyilda_ust_sinir_30(mufredat):
    t = {"ogrenci_id": "Y", "tamamlanan_yariyil": 0, "dersler": []}
    plan = [d["kod"] for d in mufredat["dersler"] if d["yariyil"] == 1]
    sonuc = ders_yuku_kontrol(t, mufredat, plan)
    assert sonuc["uygun"] is True
    assert sonuc["ust_sinir_akts"] == 30


def test_araclar_transkripti_degistirmez(s000, mufredat):
    once = copy.deepcopy(s000)
    mezuniyet_kontrol(s000, mufredat)
    ders_yuku_kontrol(s000, mufredat, ["BSM205"])
    assert s000 == once
