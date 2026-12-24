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
    assert cevap_sadelestir(ham) == ("Hayır, mezun olamazsınız, çünkü BSM488 eksik.", None)
    assert cevap_sadelestir("Evet.\n\nİkinci paragraf.") == ("Evet.\n\nİkinci paragraf.", None)
    # Baştaki başlık atılır, kalın yazılı liste korunur (eskiden yanlışlıkla siliniyordu)
    ham = "# Başarısız Dersler\n\n**BSM488** Bitirme Projesi II (FF)\n**MAT195** Matematik I (DD)"
    assert cevap_sadelestir(ham) == ("**BSM488** Bitirme Projesi II (FF)\n**MAT195** Matematik I (DD)", None)
    assert cevap_sadelestir("# Başlık\nMetin") == ("Metin", None)
    # Yalnızca JSON'dan oluşan cevap: açıklayıcı uyarı
    metin, uyari = cevap_sadelestir('```json\n{\n "hata": "Bilinmeyen araç: mezun_kontrol"\n}\n```')
    assert metin == "" and "JSON" in uyari
    # Metne karışmış JSON ayıklanır, metin kalır
    metin, uyari = cevap_sadelestir('{\n "hata": "Bilinmeyen araç"\n}\n\nBu cevap bir hata durumunu gösteriyor.')
    assert metin == "Bu cevap bir hata durumunu gösteriyor." and "JSON" in uyari


def test_sor_ogrenci_numarasi_sabitlenir(monkeypatch):
    """Model başka öğrencinin numarasını yazsa da araç oturumdaki öğrenci için çalışır (gizlilik)."""
    import src.agent.ajan as ajan
    import src.rag.indeks as indeks
    cevaplar = iter(['{"arac": "gno_hesapla", "parametreler": {"ogrenci_id": "S000"}}',
                     "Genel not ortalamanız 3,16."])
    monkeypatch.setattr(ajan, "_sohbet", lambda *a, **k: (next(cevaplar), {"sure_sn": 0.1}))
    monkeypatch.setattr(indeks, "ara", lambda soru, k: [])
    r = istemci.post("/sor", json={"ogrenci_id": "S028", "soru": "GANO?", "model": "lfm3:1.7b"}).json()
    assert r["parametreler"]["ogrenci_id"] == "S028" and r["duzeltilen_ogrenci_id"] == "S000"
    assert r["arac_sonucu"]["ortalama"] == 3.16 and r["arac_basarili"]
    assert r["kontrol"] is None  # serbest soruda otomatik kontrol yapılmaz
    assert r["arac_cikti_ham"].startswith('{"arac"') and r["ayristirma"] == "json"


def test_sor_hazir_soruda_cevap_kontrol_edilir(monkeypatch):
    """Hazır sorularda cevap Python araçlarının doğru sonucuyla karşılaştırılır (karşılaştırma ekranı)."""
    import src.agent.ajan as ajan
    import src.rag.indeks as indeks
    monkeypatch.setattr(indeks, "ara", lambda soru, k: [])
    for model_cevabi, beklenen_dogru in [("Genel not ortalamanız 3,16.", True),
                                         ("Genel not ortalamanız 2,85.", False)]:
        cevaplar = iter(['{"arac": "gno_hesapla", "parametreler": {"ogrenci_id": "S028"}}', model_cevabi])
        monkeypatch.setattr(ajan, "_sohbet", lambda *a, **k: (next(cevaplar), {"sure_sn": 0.1}))
        r = istemci.post("/sor", json={"ogrenci_id": "S028", "soru": "Genel not ortalamam kaç?",
                                       "model": "lfm3:1.7b"}).json()
        assert r["kontrol"] == {"dogru": beklenen_dogru, "beklenen": "GANO 3.16"}


def test_ogrenci_ozeti_basarisiz_ders_sayisi():
    ozet = {o["ogrenci_id"]: o for o in istemci.get("/ogrenciler").json()}
    assert ozet["S028"]["basarisiz_ders_sayisi"] == 1 and ozet["S025"]["basarisiz_ders_sayisi"] == 0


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


def test_eski_service_worker_temizlenir():
    """Telefonda eski sürüm kalmasın: service worker yerine kendini kaldıran betik sunulur."""
    r = istemci.get("/app/flutter_service_worker.js")
    assert r.status_code == 200 and "unregister" in r.text and r.headers["cache-control"] == "no-store"


def test_sonuclar_ozeti_raporla_ayni():
    o = istemci.get("/sonuclar").json()
    genel = {g["model"]: g for g in o["deney"]["genel"]}
    assert o["deney"]["calistirma"] == 450 and o["deney"]["senaryo_sayisi"] == 50
    assert genel["lfm3:1.7b"]["kural_dogrulugu"] == 62.7 and genel["gemma3:1b"]["arac_basarisi"] == 18.7
    assert len(o["deney"]["kategoriler"]) == 5 and len(o["deney"]["ornek_senaryolar"]) == 5


def test_ornek_transkriptler_yuklenebilir(tmp_path, monkeypatch):
    """Hazır örnek öğrenciler geçerli ders kodları içerir ve beklenen profilleri verir."""
    ornekler = {o["id"]: o for o in istemci.get("/ornek-transkriptler").json()}
    assert set(ornekler) == {"yeni", "matematik", "gano", "son_ders", "mezun"}
    assert ornekler["mezun"]["mezun_olabilir"] and not ornekler["son_ders"]["mezun_olabilir"]
    assert ornekler["gano"]["gano"] < 2 and ornekler["yeni"]["gano"] >= 3
    import api.main as ana
    monkeypatch.setattr(ana, "TRANSKRIPT_KLASORU", tmp_path)  # yükleme test klasörüne yazılsın
    o = ornekler["matematik"]
    r = istemci.post("/transkript", json={"tamamlanan_yariyil": o["tamamlanan_yariyil"], "aciklama": o["baslik"],
                                          "dersler": [{k: d[k] for k in ("kod", "yariyil", "donem", "harf")}
                                                      for d in o["dersler"]]})
    assert r.status_code == 201 and r.json()["ogrenci_id"] == "Y001"
