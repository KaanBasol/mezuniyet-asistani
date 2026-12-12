"""FastAPI uç noktalarının testleri (dil modeli gerektirmeyen uçlar)."""
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.tools.arac_tanimlari import TRANSKRIPT_KLASORU

istemci = TestClient(app)


def test_saglik():
    assert istemci.get("/saglik").json() == {"durum": "çalışıyor"}


def test_ogrenci_listesi():
    liste = istemci.get("/ogrenciler").json()
    assert {o["ogrenci_id"] for o in liste} >= {f"S{i:03d}" for i in range(1, 31)}


def test_ogrenci_detay():
    o = istemci.get("/ogrenciler/S028").json()
    assert o["kalan_akts"] == 10 and o["mezun_olabilir"] is False
    assert all("ad" in d and "akts" in d for d in o["dersler"])


def test_olmayan_ogrenci_404():
    assert istemci.get("/ogrenciler/S999").status_code == 404


def test_mezuniyet_ve_basarisiz():
    assert istemci.get("/ogrenciler/S025/mezuniyet").json()["mezun_olabilir"] is True
    bd = istemci.get("/ogrenciler/S012/basarisiz-dersler").json()
    assert [d["kod"] for d in bd["basarisiz_dersler"]] == ["BSM323", "CPE305"]


def test_ders_plani():
    r = istemci.post("/ogrenciler/S021/ders-plani", json={"ders_kodlari": ["BSM208"]}).json()
    assert r["uygun"] is False
    assert istemci.post("/ogrenciler/S021/ders-plani", json={"ders_kodlari": ["XYZ1"]}).status_code == 422


@pytest.fixture
def yuklenen():
    yeni = []
    yield yeni
    for oid in yeni:
        (TRANSKRIPT_KLASORU / f"{oid}.json").unlink(missing_ok=True)


def test_transkript_yukleme(yuklenen):
    r = istemci.post("/transkript", json={"tamamlanan_yariyil": 1, "dersler": [
        {"kod": "BSM101", "yariyil": 1, "donem": "guz", "harf": "AA"},
        {"kod": "MAT195", "yariyil": 1, "donem": "guz", "harf": "ff"}]})
    assert r.status_code == 201
    yuklenen.append(r.json()["ogrenci_id"])
    assert r.json()["tamamlanan_akts"] == 6
    assert istemci.get(f"/ogrenciler/{r.json()['ogrenci_id']}/basarisiz-dersler").json()[
        "basarisiz_dersler"][0]["kod"] == "MAT195"


def test_hatali_transkript_reddedilir():
    r = istemci.post("/transkript", json={"tamamlanan_yariyil": 1, "dersler": [
        {"kod": "XYZ999", "yariyil": 1, "donem": "guz", "harf": "AA"}]})
    assert r.status_code == 422


def test_cevap_sadelestir():
    from api.main import cevap_sadelestir
    ham = "Hayır, mezun olamazsınız, çünkü BSM488 eksik.\n\n# Mezuniyet Kontrolü\n\n**Madde 29**\nTekrar."
    assert cevap_sadelestir(ham) == "Hayır, mezun olamazsınız, çünkü BSM488 eksik."
    assert cevap_sadelestir("Evet.\n\nİkinci paragraf.") == "Evet.\n\nİkinci paragraf."
    assert cevap_sadelestir("# Başlık\nMetin") == "# Başlık\nMetin"


def test_mufredat_listesi():
    dersler = istemci.get("/mufredat").json()
    assert len(dersler) == 87 and sum(d["akts"] for d in dersler if d["tur"] == "zorunlu") > 0


def test_donem_ortalamalari():
    d = istemci.get("/ogrenciler/S011/donemler").json()
    assert [x["yariyil"] for x in d] == sorted(x["yariyil"] for x in d)
    son_gano = istemci.get("/ogrenciler/S011/mezuniyet").json()["gano"]
    assert d[-1]["gano"] == son_gano


def test_ana_adres_yonlendirir():
    r = istemci.get("/", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] in ("/app/", "/docs")


def test_desteklenmeyen_model():
    r = istemci.post("/sor", json={"ogrenci_id": "S001", "soru": "?", "model": "gpt-4"})
    assert r.status_code == 422
