"""Üretilen 30 sentetik transkriptin gerçekçilik ve tekrarlanabilirlik testleri."""
import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from src.tools import hesaplama as h
from src.veri.transkript_uretici import veri_kumesi_uret

KOK = Path(__file__).resolve().parent.parent
GECEN = {"AA", "BA", "BB", "CB", "CC", "DC"}


@pytest.fixture(scope="module")
def mufredat():
    return json.loads((KOK / "data/processed/mufredat.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def transkriptler():
    dosyalar = sorted((KOK / "data/transcripts").glob("S[0-9][0-9][0-9].json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in dosyalar]


def test_30_transkript_ve_5_profil(transkriptler):
    assert len(transkriptler) == 30
    assert Counter(t["profil"] for t in transkriptler) == {
        "basarili": 6, "basarisiz_dersli": 6, "eksik_akts": 6, "on_kosul": 6, "mezuniyet": 6}


def test_tum_dersler_mufredatta(transkriptler, mufredat):
    kodlar = {d["kod"] for d in mufredat["dersler"]}
    for t in transkriptler:
        assert all(d["kod"] in kodlar for d in t["dersler"]), t["ogrenci_id"]


def test_on_kosullar_ders_alinirken_saglanmis(transkriptler, mufredat):
    dersler = h.ders_sozlugu(mufredat)
    for t in transkriptler:
        for kayit in t["dersler"]:
            onceki_gecilen = {d["kod"] for d in t["dersler"]
                              if d["yariyil"] < kayit["yariyil"] and d["harf"] in GECEN}
            assert set(dersler[kayit["kod"]]["on_kosul"]) <= onceki_gecilen, (t["ogrenci_id"], kayit)


def test_gecilen_ders_tekrar_alinmaz(transkriptler):
    for t in transkriptler:
        gecildi = set()
        for kayit in sorted(t["dersler"], key=lambda d: d["yariyil"]):
            assert kayit["kod"] not in gecildi, (t["ogrenci_id"], kayit)
            if kayit["harf"] in GECEN:
                gecildi.add(kayit["kod"])


def test_tekrar_ayni_donem_turunde(transkriptler):
    for t in transkriptler:
        donemler = defaultdict(set)
        for kayit in t["dersler"]:
            donemler[kayit["kod"]].add(kayit["donem"])
        assert all(len(d) == 1 for d in donemler.values()), t["ogrenci_id"]


def test_donem_akts_sinirlari(transkriptler, mufredat):
    dersler = h.ders_sozlugu(mufredat)
    for t in transkriptler:
        yuk = Counter()
        for kayit in t["dersler"]:
            yuk[kayit["yariyil"]] += dersler[kayit["kod"]]["akts"]
        for yy, akts in yuk.items():
            assert akts <= (30 if yy <= 2 else 40), (t["ogrenci_id"], yy, akts)


def test_yariyil_sayisi_tutarli(transkriptler):
    for t in transkriptler:
        assert max(d["yariyil"] for d in t["dersler"]) == t["tamamlanan_yariyil"], t["ogrenci_id"]


def test_mezuniyet_profili_cesitli(transkriptler, mufredat):
    mez = [h.mezuniyet_kontrol(t, mufredat) for t in transkriptler if t["profil"] == "mezuniyet"]
    assert sum(m["mezun_olabilir"] for m in mez) >= 2
    assert sum(not m["mezun_olabilir"] for m in mez) >= 2


def test_uretim_tekrarlanabilir(transkriptler, mufredat):
    """Aynı tohumla yeniden üretilen veri kümesi kayıtlı dosyalarla birebir aynı olmalı."""
    assert veri_kumesi_uret(mufredat) == transkriptler
