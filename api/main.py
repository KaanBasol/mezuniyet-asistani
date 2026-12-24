"""FastAPI sunucusu: Flutter mobil uygulamasının bağlandığı arayüz (TÜBİTAK formu 2.6).

Dil modelleri ve hesaplama araçları bu bilgisayarda çalışır; mobil uygulama yalnızca bu API'yi çağırır.

Çalıştırma (aynı Wi-Fi'daki telefondan erişim için 0.0.0.0):
  .\\.venv\\Scripts\\python.exe -m uvicorn api.main:app --host 0.0.0.0 --port 8000
Uygulama: http://<bilgisayarın IP adresi>:8000  (mobil/build/web derlenmişse)
Belgeler: http://localhost:8000/docs
"""
import json
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.tools import hesaplama as h
from src.tools.arac_tanimlari import TRANSKRIPT_KLASORU, mufredat_yukle, transkript_yukle
from src.tools.kurallar import GECERLI_NOTLAR
from src.veri.transkript_uretici import ders_satiri_zenginlestir

WEB_UYGULAMA = Path(__file__).resolve().parent.parent / "mobil/build/web"

app = FastAPI(title="Mezuniyet Planlama Asistanı API",
              description="Küçük dil modelleriyle ajan tabanlı mezuniyet ve ders planlama asistanı (araştırma prototipi). "
                          "Sonuçlar resmî akademik danışmanlık yerine geçmez.",
              version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

MODELLER = {"lfm3:1.7b": "LFM3-1.7B", "qwen2.5:1.5b": "Qwen2.5-1.5B-Instruct", "gemma3:1b": "Gemma-3-1B-IT"}
VARSAYILAN_MODEL = "lfm3:1.7b"


def _modelleri_isit() -> None:
    """Sunucu açılınca modelleri arka planda belleğe yükler; böylece uygulamada ilk soru beklemez.
    Ollama kapalıysa ya da model yoksa sessizce geçer (sunucu yine çalışır)."""
    import ollama

    from src.agent.ajan import BELLEKTE_KALMA, SECENEKLER
    for model in MODELLER:
        try:
            # Bağlam boyutu sohbetteki ile aynı olmalı; farklıysa Ollama modeli ilk soruda yeniden yükler.
            ollama.generate(model=model, prompt="", keep_alive=BELLEKTE_KALMA,
                            options={"num_ctx": SECENEKLER["num_ctx"]})
        except Exception:
            pass


@app.on_event("startup")
def _baslangic() -> None:
    import os
    import threading
    if os.environ.get("MODEL_ISITMA", "1") == "0":  # ör. yalnızca ekranları denerken modeller yüklenmesin
        return
    threading.Thread(target=_modelleri_isit, daemon=True).start()


class SoruIstegi(BaseModel):
    ogrenci_id: str = Field(examples=["S028"])
    soru: str = Field(examples=["Mezun olabilir miyim?"])
    model: str = Field(default=VARSAYILAN_MODEL, examples=list(MODELLER))


class DersPlani(BaseModel):
    ders_kodlari: list[str] = Field(examples=[["BSM323", "CPE305"]])


class TranskriptDers(BaseModel):
    kod: str
    yariyil: int = Field(ge=1, le=14)
    donem: str = Field(pattern="^(guz|bahar)$")
    harf: str


class TranskriptYukleme(BaseModel):
    tamamlanan_yariyil: int = Field(ge=0, le=14)
    dersler: list[TranskriptDers]
    aciklama: str = ""


def _ogrenci(ogrenci_id: str) -> dict:
    try:
        return transkript_yukle(ogrenci_id)
    except h.AracHatasi as e:
        raise HTTPException(404, str(e))


def _ozet(t: dict, m: dict) -> dict:
    mez = h.mezuniyet_kontrol(t, m) if t["dersler"] else None
    return {
        "ogrenci_id": t["ogrenci_id"], "aciklama": t.get("aciklama", ""),
        "tamamlanan_yariyil": t["tamamlanan_yariyil"],
        "gano": mez["gano"] if mez else None,
        "tamamlanan_akts": mez["tamamlanan_akts"] if mez else 0,
        "kalan_akts": mez["kalan_akts"] if mez else m["mezuniyet"]["toplam_akts"],
        "mezun_olabilir": mez["mezun_olabilir"] if mez else False,
        # Ana sayfadaki özet ve filtreler için
        "basarisiz_ders_sayisi": len(h.basarisiz_dersler(t, m)["basarisiz_dersler"]) if t["dersler"] else 0,
    }


@app.get("/", include_in_schema=False)
def ana_sayfa():
    """Ana adres: derlenmiş mobil uygulama varsa ona, yoksa API deneme sayfasına yönlendirir."""
    return RedirectResponse("/app/" if (WEB_UYGULAMA / "index.html").exists() else "/docs")


@app.get("/mufredat")
def mufredat():
    """Ders planlama ekranı için müfredattaki dersler."""
    m = mufredat_yukle()
    return [{"kod": d["kod"], "ad": d["ad"], "akts": d["akts"], "yariyil": d["yariyil"], "tur": d["tur"],
             "secmeli_grup": d["secmeli_grup"], "on_kosul": d["on_kosul"]} for d in m["dersler"]]


@app.get("/ogrenciler/{ogrenci_id}/donemler")
def donemler(ogrenci_id: str):
    """Her yarıyılın dönem ortalaması ve o yarıyıl sonundaki GANO (özet ekranındaki grafik için)."""
    t, m = _ogrenci(ogrenci_id), mufredat_yukle()
    sonuc = []
    for yy in sorted({d["yariyil"] for d in t["dersler"]}):
        donem = h.gno_hesapla(t, m, yariyil=yy)
        kesit = {**t, "dersler": [d for d in t["dersler"] if d["yariyil"] <= yy]}
        sonuc.append({"yariyil": yy, "donem_ortalamasi": donem["ortalama"],
                      "akts": donem["hesaba_katilan_akts"], "gano": h.gno_hesapla(kesit, m)["ortalama"]})
    return sonuc


@app.get("/saglik")
def saglik():
    return {"durum": "çalışıyor"}


@app.get("/modeller")
def modeller():
    return [{"id": k, "ad": v} for k, v in MODELLER.items()]


@app.get("/ogrenciler")
def ogrenciler():
    m = mufredat_yukle()
    dosyalar = sorted(TRANSKRIPT_KLASORU.glob("[SY][0-9][0-9][0-9].json"))
    return [_ozet(json.loads(f.read_text(encoding="utf-8")), m) for f in dosyalar]


@app.get("/ogrenciler/{ogrenci_id}")
def ogrenci(ogrenci_id: str):
    t, m = _ogrenci(ogrenci_id), mufredat_yukle()
    return {**_ozet(t, m), "dersler": [ders_satiri_zenginlestir(d, m) for d in t["dersler"]]}


@app.get("/ogrenciler/{ogrenci_id}/mezuniyet")
def mezuniyet(ogrenci_id: str):
    return h.mezuniyet_kontrol(_ogrenci(ogrenci_id), mufredat_yukle())


@app.get("/ogrenciler/{ogrenci_id}/basarisiz-dersler")
def basarisiz(ogrenci_id: str):
    return h.basarisiz_dersler(_ogrenci(ogrenci_id), mufredat_yukle())


@app.post("/ogrenciler/{ogrenci_id}/ders-plani")
def ders_plani(ogrenci_id: str, plan: DersPlani):
    try:
        return h.ders_yuku_kontrol(_ogrenci(ogrenci_id), mufredat_yukle(), plan.ders_kodlari)
    except h.AracHatasi as e:
        raise HTTPException(422, str(e))


@app.get("/ornek-transkriptler")
def ornek_transkriptler():
    """Transkript yükleme ekranındaki hazır sentetik öğrenciler (tek dokunuşla yeni öğrenci eklemek için)."""
    from src.veri.ornek_senaryolar import ornek_senaryolar
    m = mufredat_yukle()
    sonuc = []
    for s in ornek_senaryolar(m):
        t = {"tamamlanan_yariyil": s["tamamlanan_yariyil"],
             "dersler": [ders_satiri_zenginlestir(d, m) for d in s["dersler"]]}
        mez = h.mezuniyet_kontrol(t, m)
        sonuc.append({**s, "ders_sayisi": len(s["dersler"]), "gano": mez["gano"],
                      "tamamlanan_akts": mez["tamamlanan_akts"], "mezun_olabilir": mez["mezun_olabilir"]})
    return sonuc


@app.post("/transkript", status_code=201)
def transkript_yukle_uc(veri: TranskriptYukleme):
    """Sentetik bir transkript yükler; Y001, Y002... numarası verilir. Gerçek kişisel veri yüklenmemelidir."""
    m = mufredat_yukle()
    kodlar = h.ders_sozlugu(m)
    for d in veri.dersler:
        if d.kod.upper() not in kodlar:
            raise HTTPException(422, f"Müfredatta olmayan ders: {d.kod}")
        if d.harf.upper() not in GECERLI_NOTLAR:
            raise HTTPException(422, f"Geçersiz harf notu: {d.harf}")
    mevcut = [int(re.sub(r"\D", "", f.stem)) for f in TRANSKRIPT_KLASORU.glob("Y[0-9][0-9][0-9].json")]
    yeni_id = f"Y{(max(mevcut) + 1 if mevcut else 1):03d}"
    t = {"ogrenci_id": yeni_id, "profil": "yuklenen", "aciklama": veri.aciklama or "Yüklenen transkript",
         "program": m["program"], "tamamlanan_yariyil": veri.tamamlanan_yariyil,
         "dersler": [ders_satiri_zenginlestir({"kod": d.kod.upper(), "yariyil": d.yariyil, "donem": d.donem,
                                               "harf": d.harf.upper()}, m) for d in veri.dersler]}
    (TRANSKRIPT_KLASORU / f"{yeni_id}.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    return _ozet(t, m)


JSON_CEVAP_UYARISI = ("Model cevabı Türkçe cümle yerine veri biçiminde (JSON) yazdı; bu bir biçim hatasıdır. "
                      "Doğru değerler için Durum ekranına bakın.")


def cevap_sadelestir(cevap: str) -> tuple[str, str | None]:
    """Uygulamada gösterilecek cevabı hazırlar; (cevap, uyarı) döndürür.

    Küçük modeller bazen asıl cevabın başına "# Başlık" koyar ya da cevaptan sonra "# Başlık" ile başlayan
    ve aynı bilgiyi tekrarlayan bölümler yazar. Baştaki başlık atılır; sonraki ilk başlıktan itibaren
    gösterilmez. Cevap yalnızca JSON'dan oluşuyorsa (ör. Gemma) kullanıcıya açıklayıcı bir uyarı verilir.
    Deney puanlaması bu işlemden etkilenmez (ham cevap puanlanır ve "ham_cevap" alanında döner).
    """
    metin = re.sub(r"```(?:json)?\s*(.*?)```", r"\1", cevap.strip(), flags=re.DOTALL).strip()
    if re.fullmatch(r"\{.*\}", metin, flags=re.DOTALL):
        return "", JSON_CEVAP_UYARISI
    # Metnin arasına karışmış JSON nesnelerini ayıkla (ör. {"hata": "Bilinmeyen araç: ..."})
    temiz = re.sub(r"\{[^{}]*\"\w+\"\s*:[^{}]*\}", "", metin).strip()
    if temiz != metin:
        sonuc, _ = cevap_sadelestir(temiz) if temiz else ("", None)
        return sonuc, JSON_CEVAP_UYARISI
    paragraflar = [p.strip() for p in re.split(r"\n\s*\n", metin) if p.strip()]
    while paragraflar and re.match(r"#+\s", paragraflar[0]):
        ilk = re.sub(r"^#+\s.*(\n|$)", "", paragraflar[0], count=1).strip()
        paragraflar = ([ilk] if ilk else []) + paragraflar[1:]
    tutulan = []
    for p in paragraflar:
        if tutulan and re.match(r"#+\s", p):
            break
        tutulan.append(p)
    sonuc = "\n\n".join(tutulan).strip()
    if re.search(r"\{\s*\"\w+\"\s*:", sonuc):
        return sonuc, JSON_CEVAP_UYARISI
    return (sonuc or cevap.strip()), None


@app.get("/sonuclar")
def sonuclar():
    """Uygulamadaki "Araştırma sonuçları" sayfası: deney ve uygulama kontrolü özetleri (rapor.md ile aynı sayılar)."""
    from src.deney.sonuc_ozeti import ozet
    return ozet()


@app.post("/sor")
def sor(istek: SoruIstegi):
    """Öğrencinin sorusunu ajan ile cevaplar: RAG + küçük dil modeli + hesaplama aracı."""
    if istek.model not in MODELLER:
        raise HTTPException(422, f"Desteklenmeyen model. Seçenekler: {list(MODELLER)}")
    t = _ogrenci(istek.ogrenci_id)
    from src.agent.ajan import cevapla
    from src.deney.cevap_kontrolu import SORU_TURU, dogru_mu
    from src.rag.indeks import ara
    parcalar = ara(istek.soru, 5)
    # ogrenci_sabit: öğrenci yalnızca kendi verisini görebilir (model başka numara yazsa da)
    # Uygulama yönerge v3 kullanır (deney sonuçları v2 iledir; bkz. src/agent/ajan.py)
    k = cevapla(istek.model, istek.soru, istek.ogrenci_id.upper(), parcalar, ogrenci_sabit=True, yonerge="v3")
    cevap, cevap_uyarisi = cevap_sadelestir(k["cevap"])
    # Hazır sorularda cevap, Python araçlarının doğru sonucuyla otomatik karşılaştırılır (karşılaştırma ekranı)
    kontrol = None
    if istek.soru.strip() in SORU_TURU:
        dogru, beklenen = dogru_mu(SORU_TURU[istek.soru.strip()], cevap, t, mufredat_yukle())
        kontrol = {"dogru": dogru, "beklenen": beklenen}
    return {
        "cevap": cevap,
        "cevap_uyarisi": cevap_uyarisi,
        "ham_cevap": k["cevap"],
        "model": MODELLER[istek.model],
        "arac": k["arac"], "parametreler": k["parametreler"], "arac_sonucu": k["arac_sonucu"],
        # Araç gerçekten çalıştı mı? (ör. Gemma'nın uydurduğu "mezun_kontrol" gibi adlar çalışmaz)
        "arac_basarili": isinstance(k["arac_sonucu"], dict) and "hata" not in k["arac_sonucu"]
                         and k["arac"] not in (None, "yok", "none", "null"),
        "duzeltilen_ogrenci_id": k.get("duzeltilen_ogrenci_id"),
        "duzeltilen_arac": k.get("duzeltilen_arac"), "yonerge": k["yonerge"], "yeniden_denemeler": k.get("yeniden_denemeler", []),
        # "Nasıl cevapladı?" paneli için ajanın ara adımları
        "arac_cikti_ham": k["arac_cikti_ham"], "ayristirma": k["ayristirma"],
        "sure_arac_secimi_sn": k["sure_arac_secimi_sn"],
        "ilgili_maddeler": [{"belge": p["belge_adi"], "madde": p["madde"], "baslik": p["baslik"],
                             "metin": p["metin"]} for p in parcalar],
        "sure_sn": k["sure_toplam_sn"],
        "kontrol": kontrol,
        "uyari": "Bu cevap araştırma prototipi tarafından üretilmiştir; resmî danışmanlık yerine geçmez.",
    }


# Derlenmiş Flutter web uygulaması (mobil/build/web) aynı adresten sunulur: telefon tarayıcısı
# http://<bilgisayar IP>:8000 adresini açınca uygulama gelir. API uçları bundan önce tanımlanmıştır.
#
# Telefonda eski sürümün kalmaması için:
# * Uygulama dosyaları "önce sunucuya sor" (no-cache) başlığıyla gönderilir.
# * Eski derlemelerin kaydettiği Flutter service worker'ı yerine, önbelleği silip kendini kaldıran
#   küçük bir betik sunulur (tarayıcı service worker'ı güncellerken bunu alır ve eski sürüm temizlenir).
SW_TEMIZLEYICI = """self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) await caches.delete(k);
  await self.registration.unregister();
  for (const c of await self.clients.matchAll({type: 'window'})) c.navigate(c.url);
})()));
"""


@app.get("/app/flutter_service_worker.js", include_in_schema=False)
def service_worker_temizleyici():
    return Response(SW_TEMIZLEYICI, media_type="application/javascript", headers={"Cache-Control": "no-store"})


@app.middleware("http")
async def uygulama_onbellegi(istek, sonraki):
    yanit = await sonraki(istek)
    if istek.url.path.startswith("/app") and "cache-control" not in yanit.headers:
        yanit.headers["Cache-Control"] = "no-cache"
    return yanit


if WEB_UYGULAMA.exists():
    app.mount("/app", StaticFiles(directory=WEB_UYGULAMA, html=True), name="uygulama")
