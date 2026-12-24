"""Ajan tabanlı mezuniyet ve ders planlama asistanı.

Akış (TÜBİTAK formu, Şekil 2):
  1. Soru için yönetmelikten ilgili 5 parça getirilir (RAG).
  2. Dil modeli, ORTAK bir metin biçimiyle hangi aracı hangi parametrelerle çağıracağını yazar.
  3. Araç Python'da doğrulanıp çalıştırılır (hesabı model yapmaz).
  4. Dil modeli araç sonucunu ve yönetmelik maddelerini kullanarak Türkçe cevap yazar.

Ortak araç çağırma biçimi: Gemma 3'ün Ollama sürümü yerleşik araç çağırmayı desteklemediği için
tüm modellere aynı sistem yönergesiyle JSON çıktısı yazdırılır ve çıktı aynı ayrıştırıcıyla okunur.
Böylece üç model birebir aynı koşulda karşılaştırılır (formdaki risk 4'ün B planı).
"""
import ast
import json
import re
import time
from functools import lru_cache

import ollama

from src.tools.arac_tanimlari import ARAC_TANIMLARI, arac_cagir

MODELLER = {
    "LFM3-1.7B": "lfm3:1.7b",
    "Qwen2.5-1.5B-Instruct": "qwen2.5:1.5b",
    "Gemma-3-1B-IT": "gemma3:1b",
}
SECENEKLER = {"temperature": 0, "seed": 42, "num_ctx": 8192}
# Küçük modeller bazen durmadan üretmeye devam eder; her adım için üst sınır konur.
ARAC_ADIMI_MAKS_BELIRTEC = 200
CEVAP_ADIMI_MAKS_BELIRTEC = 250
# Model cevabı bitirdikten sonra yeni bir başlık / yeni soru / ikinci bir "Cevap" üretmeye başlarsa
# üretim durdurulur. Üç modele de aynı şekilde uygulanır (adil karşılaştırma).
DURDURMA_DIZILERI = ["\nSoru:", "\nCevap:", "\n**Cevap"]


def _arac_listesi() -> str:
    satirlar = []
    for t in ARAC_TANIMLARI:
        p = t["parameters"]
        params = ", ".join(f"{ad}{'' if ad in p['required'] else '?'}: {o['type']}"
                           for ad, o in p["properties"].items())
        satirlar.append(f"- {t['name']}({params}): {t['description']}")
    return "\n".join(satirlar)


ARAC_SISTEM = """Sen Karabük Üniversitesi Bilgisayar Mühendisliği öğrencilerine yardım eden bir akademik danışman asistanısın.
Hesaplamaları ASLA kendin yapma; bunun yerine aşağıdaki araçlardan birini seç.

ARAÇLAR (? işaretli parametre isteğe bağlıdır):
{araclar}

İLGİLİ YÖNETMELİK MADDELERİ:
{maddeler}

Öğrencinin numarası: {ogrenci_id}

Cevabın YALNIZCA tek bir JSON nesnesi olsun, başka hiçbir şey yazma. Biçim:
{{"arac": "<araç adı>", "parametreler": {{...}}}}
Örnek: {{"arac": "on_kosul_kontrol", "parametreler": {{"ogrenci_id": "S000", "ders_kodu": "BSM208"}}}}"""

CEVAP_SISTEM = """Sen Karabük Üniversitesi Bilgisayar Mühendisliği öğrencilerine yardım eden bir akademik danışman asistanısın.
Öğrencinin sorusunu, aşağıdaki ARAÇ SONUCU ve YÖNETMELİK MADDELERİNE dayanarak cevapla.

Cevap kuralları:
1. {karar_kurali}
2. Ardından nedenleri açıkla. Dersleri kodu ve adıyla yaz. Sayıları araç sonucundan aynen al, hesaplama yapma.
3. Dayandığın maddeyi belirt (ör. "Yönetmelik Madde 29").
4. Öğrenciye "siz" diye hitap et. Normal Türkçe cümlelerle düz metin yaz; JSON, kod, başlık, madde imi,
   ** veya # kullanma.
5. En fazla 4 cümlelik tek bir cevap yaz ve bitir.

İLGİLİ YÖNETMELİK MADDELERİ:
{maddeler}

ARAÇ: {arac}
ARAÇ SONUCU:
{sonuc}"""

# Araç sonucundaki evet/hayır alanı. Karar Python tarafından verilmiştir; model yalnızca cümleye döker.
KARAR_ALANLARI = {"mezuniyet_kontrol": "mezun_olabilir", "on_kosul_kontrol": "alinabilir",
                  "ders_yuku_kontrol": "uygun"}


CEVAP_BASLANGICLARI = {
    ("mezuniyet_kontrol", True): "Evet, mezun olabilirsiniz, çünkü",
    ("mezuniyet_kontrol", False): "Hayır, şu an mezun olamazsınız, çünkü",
    ("on_kosul_kontrol", True): "Evet, bu dersi alabilirsiniz, çünkü",
    ("on_kosul_kontrol", False): "Hayır, bu dersi şu an alamazsınız, çünkü",
    ("ders_yuku_kontrol", True): "Evet, bu ders planı uygundur, çünkü",
    ("ders_yuku_kontrol", False): "Hayır, bu ders planı uygun değildir, çünkü",
}


def karar_kurali(arac: str | None, sonuc: dict) -> str:
    """Python aracının evet/hayır kararını cevabın ilk cümlesine yansıtacak yönergeyi üretir."""
    alan = KARAR_ALANLARI.get(arac or "")
    if not alan or not isinstance(sonuc, dict) or alan not in sonuc:
        return "Soruya ilk cümlede doğrudan ve tam bir cümleyle cevap ver."
    baslangic = CEVAP_BASLANGICLARI[(arac, bool(sonuc[alan]))]
    return (f"Araç sonucuna göre karar: {'EVET' if sonuc[alan] else 'HAYIR'} ({alan} = "
            f"{'true' if sonuc[alan] else 'false'}). Cevabın ilk cümlesi \"{baslangic} ...\" diye başlasın "
            "ve nedenlerle tamamlansın.")


# ---------------------------------------------------------------------------------------------------
# Yönerge v3 (yalnızca mobil uygulamada). Deney sonuçları v2 ile alınmıştır; v2 metinleri yukarıda
# değiştirilmeden durur ve deney betikleri v2 kullanır. v3, uygulama kabul kontrolünde görülen
# hatalara yöneliktir (experiments/results/uygulama_kontrolu.md):
#   * Araç listesinde parametre açıklamaları da verilir (LFM3 GANO sorusunda "yariyil" yazıyordu).
#   * Hangi soru türünün hangi araca gittiği yazılır (Qwen/Gemma yanlış veya uydurma araç seçiyordu).
#   * Örnekte S000 yerine öğrencinin kendi numarası kullanılır (Qwen örneği kopyalıyordu).
#   * Her araç için karar cümlesi Python sonucundan hazırlanır; olumlu sonuçlarda da gerekçe verilir
#     (mezun olabilen öğrencide gerekçe listesi boştu, model yönerge metnini kopyalıyordu).
# ---------------------------------------------------------------------------------------------------

ARAC_YONLENDIRME = """Hangi aracı seçeceğin:
- Mezun olup olamayacağı → mezuniyet_kontrol
- Genel not ortalaması (GANO, GNO, ortalama) → gno_hesapla. "yariyil" parametresini YALNIZCA öğrenci belirli bir yarıyılın ortalamasını sorarsa ver; genel ortalamada verme.
- Tamamlanan / kalan AKTS, mezuniyete kaç kredi kaldığı → akts_durumu
- Kaldığı, başarısız olduğu ya da tekrar alacağı dersler → basarisiz_dersler
- Belirli bir dersi alıp alamayacağı, ön koşullar → on_kosul_kontrol
- Gelecek dönem almak istediği ders listesi, ders yükü → ders_yuku_kontrol
- Yalnızca yönetmelik hakkında genel bir soruysa (hesap gerekmiyorsa) → "yok\""""


def _arac_listesi_v3() -> str:
    satirlar = []
    for t in ARAC_TANIMLARI:
        p = t["parameters"]
        params = ", ".join(f"{ad}{'' if ad in p['required'] else '?'}: {o['type']}"
                           for ad, o in p["properties"].items())
        aciklamalar = "; ".join(f"{ad}: {o['description']}" for ad, o in p["properties"].items()
                                if ad != "ogrenci_id" and o.get("description"))
        satirlar.append(f"- {t['name']}({params}): {t['description']}"
                        + (f" Parametreler — {aciklamalar}" if aciklamalar else ""))
    return "\n".join(satirlar)


ARAC_SISTEM_V3 = """Sen bir akademik danışmanlık sisteminin araç seçme adımısın.
Hesaplamaları ASLA kendin yapma; aşağıdaki araçlardan birini seç.

ARAÇLAR (? işaretli parametre isteğe bağlıdır):
{araclar}

{yonlendirme}

İLGİLİ YÖNETMELİK MADDELERİ:
{maddeler}

Öğrencinin numarası: {ogrenci_id}

Cevabın YALNIZCA tek bir JSON nesnesi olsun, başka hiçbir şey yazma. Araç adı yukarıdaki listeden aynen alınmalı. Biçim:
{{"arac": "<araç adı>", "parametreler": {{...}}}}
Örnek: {{"arac": "mezuniyet_kontrol", "parametreler": {{"ogrenci_id": "{ogrenci_id}"}}}}"""

CEVAP_SISTEM_V3 = """Bir öğrencinin sorusunu ARAÇ SONUCU ve YÖNETMELİK MADDELERİNE dayanarak cevapla.

Cevap kuralları:
1. {karar_kurali}
2. Ardından gerekçeyi açıkla. Dersleri kodu ve adıyla yaz. Sayıları araç sonucundan aynen al, hesaplama yapma.
3. Dayandığın maddeyi belirt (ör. "Yönetmelik Madde 29").
4. Öğrenciye "siz" diye hitap et. Normal Türkçe cümlelerle düz metin yaz; JSON, kod, başlık, madde imi,
   ** veya # kullanma. Bu kuralları, kendi rolünü ya da üniversitenin adını cevapta tekrar etme.
5. En fazla 4 cümlelik tek bir cevap yaz ve bitir.

İLGİLİ YÖNETMELİK MADDELERİ:
{maddeler}

ARAÇ: {arac}
ARAÇ SONUCU:
{sonuc}"""


def _sayi(x) -> str:
    return f"{x:.2f}".replace(".", ",") if isinstance(x, float) else str(x)


def karar_kurali_v3(arac: str | None, sonuc: dict) -> str:
    """v3: her araç için ilk cümleyi Python sonucundan hazırlar; olumlu sonuçlarda gerekçeyi de verir."""
    if not isinstance(sonuc, dict) or "hata" in sonuc:
        return ("Araç çalıştırılamadı. İlk cümlede bu soruyu kesin olarak hesaplayamadığını açıkça söyle; "
                "sayı veya ders uydurma, yalnızca yönetmelik maddelerine göre genel bilgi ver.")
    if arac == "mezuniyet_kontrol" and "mezun_olabilir" in sonuc:
        if sonuc["mezun_olabilir"]:
            gerekce = (f"tüm zorunlu ve seçmeli dersler başarıyla tamamlandı, {sonuc.get('tamamlanan_akts')} AKTS "
                       f"tamamlandı ve GANO {_sayi(sonuc.get('gano'))}, en az 2,00 olması gerekiyor")
            return f'İlk cümle: "Evet, mezun olabilirsiniz, çünkü {gerekce}." Bu gerekçeyi kullan.'
        return ('İlk cümle "Hayır, şu an mezun olamazsınız, çünkü ..." diye başlasın ve araç sonucundaki '
                '"nedenler" listesiyle tamamlansın.')
    if arac == "gno_hesapla" and "ortalama" in sonuc:
        if str(sonuc.get("tur", "")).upper().startswith("GANO"):
            return f'İlk cümle: "Genel not ortalamanız (GANO) {_sayi(sonuc["ortalama"])}." Başka bir ortalama değeri yazma.'
        return (f'İlk cümle: "{sonuc.get("tur")} {_sayi(sonuc["ortalama"])}." Bunun genel ortalama değil, '
                "tek bir yarıyılın ortalaması olduğunu belirt.")
    if arac == "akts_durumu" and "kalan_akts" in sonuc:
        return (f'İlk cümle: "Mezuniyet için {_sayi(sonuc["kalan_akts"])} AKTS kaldı; şu ana kadar '
                f'{_sayi(sonuc["tamamlanan_akts"])} AKTS tamamladınız ve toplam '
                f'{_sayi(sonuc["mezuniyet_icin_gereken_akts"])} AKTS gerekiyor."')
    if arac == "basarisiz_dersler" and "basarisiz_dersler" in sonuc:
        dersler = sonuc["basarisiz_dersler"]
        if not dersler:
            return 'İlk cümle: "Başarısız olduğunuz bir ders bulunmuyor." Ders kodu uydurma.'
        liste = ", ".join(f"{d['kod']} {d['ad']} ({d['harf']})" for d in dersler)
        return (f'İlk cümle: "Şu derslerden başarısız oldunuz: {liste}." Ardından her dersin tekrar '
                "dönemini araç sonucundan yaz.")
    return karar_kurali(arac, sonuc)


def arac_adini_duzelt(ad: str | None) -> str | None:
    """Modelin yazdığı araç adı listede yoksa en yakın geçerli adı döndürür (ör. mezun_kontrol →
    mezuniyet_kontrol). Yalnızca uygulamada kullanılır; deneyde yanlış araç olarak ölçülür."""
    import difflib
    gecerli = [t["name"] for t in ARAC_TANIMLARI]
    if not ad or ad in gecerli or ad in ("yok", "none", "null"):
        return None
    yakin = difflib.get_close_matches(ad, gecerli, n=1, cutoff=0.75)
    return yakin[0] if yakin else None


def _duz_metin_degil(cevap: str) -> bool:
    """Cevap boş mu ya da düz metin yerine JSON/kod bloğuyla mı başlıyor?"""
    c = (cevap or "").strip()
    return not c or c.startswith(("{", "[", "```"))


def maddeleri_bicimle(parcalar: list[dict]) -> str:
    return "\n\n".join(p["metin"] for p in parcalar) if parcalar else "(madde getirilmedi)"


def arac_cagrisini_ayristir(metin: str) -> dict:
    """Model çıktısından araç çağrısını çıkarır.

    Döner: {"durum": "json" | "cagri_ifadesi" | "basarisiz", "arac": str|None, "parametreler": dict}
    """
    metin = re.sub(r"```(?:json)?", "", metin or "")
    # 1) JSON nesnesi: ilk dengeli { ... } bloğu
    for bas in [m.start() for m in re.finditer(r"\{", metin)]:
        derinlik = 0
        for i in range(bas, len(metin)):
            derinlik += {"{": 1, "}": -1}.get(metin[i], 0)
            if derinlik == 0:
                try:
                    veri = json.loads(metin[bas:i + 1])
                except json.JSONDecodeError:
                    break
                arac = veri.get("arac") or veri.get("tool") or veri.get("name") or veri.get("function")
                params = veri.get("parametreler") or veri.get("arguments") or veri.get("parameters") or {}
                if arac:
                    return {"durum": "json", "arac": str(arac), "parametreler": params}
                break
    # 2) Fonksiyon çağrısı ifadesi: mezuniyet_kontrol(ogrenci_id="S001")  (ör. LFM3'ün kendi biçimi)
    for m in re.finditer(r"\b([a-z_]+)\((.*?)\)", metin, re.S):
        try:
            cagri = ast.parse(f"f({m.group(2)})", mode="eval").body
            params = {k.arg: ast.literal_eval(k.value) for k in cagri.keywords}
            return {"durum": "cagri_ifadesi", "arac": m.group(1), "parametreler": params}
        except (SyntaxError, ValueError):
            continue
    return {"durum": "basarisiz", "arac": None, "parametreler": {}}


@lru_cache(maxsize=None)
def dusunme_destegi(model: str) -> bool:
    """LFM3 gibi 'düşünen' modellerde düşünme modu vardır; adil karşılaştırma için kapatılır."""
    try:
        return "thinking" in (ollama.show(model).capabilities or [])
    except Exception:
        return False


# Model kullanılmadığında bellekte kalma süresi (Ollama varsayılanı 5 dk). Uzun tutmak, tanıtım sırasında
# modelin yeniden yüklenmesini (ilk soruda ~30 sn) önler; cevapları etkilemez.
BELLEKTE_KALMA = "30m"


def _sohbet(model: str, sistem: str, soru: str, secenekler: dict | None, maks_belirtec: int) -> tuple[str, dict]:
    t0 = time.perf_counter()
    ek = {"think": False} if dusunme_destegi(model) else {}
    try:
        r = ollama.chat(model=model, **ek, keep_alive=BELLEKTE_KALMA, options={**(secenekler or SECENEKLER), "num_predict": maks_belirtec,
                                                    "stop": DURDURMA_DIZILERI},
                        messages=[{"role": "system", "content": sistem}, {"role": "user", "content": soru}])
    except ollama.ResponseError as e:
        # Ör. "token repeat limit reached": model aynı belirteci döngüyle tekrarladı; Ollama üretimi kesti.
        # Bu bir model davranışıdır: deney durmaz, boş çıktı olarak kaydedilir.
        return "", {"sure_sn": round(time.perf_counter() - t0, 3), "girdi_belirtec": None,
                    "cikti_belirtec": None, "uretim_hatasi": str(e.error)[:200]}
    return r.message.content, {
        "sure_sn": round(time.perf_counter() - t0, 3),
        "girdi_belirtec": r.prompt_eval_count, "cikti_belirtec": r.eval_count,
    }


def cevapla(model: str, soru: str, ogrenci_id: str, parcalar: list[dict],
            secenekler: dict | None = None, ogrenci_sabit: bool = False, yonerge: str = "v2") -> dict:
    """Bir soruyu uçtan uca işler ve deney için gereken her şeyi kayıt olarak döndürür.

    parcalar: RAG ile önceden getirilmiş yönetmelik parçaları (tüm modellere aynısı verilir).
    secenekler: Ollama üretim ayarları (sıcaklık, tohum vb.); verilmezse SECENEKLER.
    ogrenci_sabit: Uygulamada True. Öğrenci yalnızca kendi verisine erişebilsin diye modelin yazdığı
        ogrenci_id, oturumdaki öğrencinin numarasıyla değiştirilir (gizlilik önlemi). Deneyde False:
        modelin yazdığı parametre olduğu gibi kullanılır ve hatalı_parametre olarak ölçülür.
    yonerge: "v2" (deney) ya da "v3" (uygulama). v3'te ayrıca listede olmayan ama geçerli bir araca çok
        benzeyen araç adları düzeltilir ve kayda "duzeltilen_arac" olarak yazılır.
    """
    maddeler = maddeleri_bicimle(parcalar)
    t0 = time.perf_counter()
    v3 = yonerge == "v3"

    arac_sistem = (ARAC_SISTEM_V3.format(araclar=_arac_listesi_v3(), yonlendirme=ARAC_YONLENDIRME,
                                         maddeler=maddeler, ogrenci_id=ogrenci_id) if v3 else
                   ARAC_SISTEM.format(araclar=_arac_listesi(), maddeler=maddeler, ogrenci_id=ogrenci_id))
    ham1, olcum1 = _sohbet(model, arac_sistem, soru, secenekler, ARAC_ADIMI_MAKS_BELIRTEC)
    cagri = arac_cagrisini_ayristir(ham1)
    yeniden_denemeler = []
    if v3 and cagri["durum"] == "basarisiz":
        # v3: model araç çağrısı yazmadıysa bir kez daha, yalnızca JSON istenerek sorulur
        ham1, olcum1 = _sohbet(model, arac_sistem, soru + "\n\n(Yalnızca araç çağrısını JSON olarak yaz.)",
                               secenekler, ARAC_ADIMI_MAKS_BELIRTEC)
        cagri = arac_cagrisini_ayristir(ham1)
        yeniden_denemeler.append("arac_adimi")
    duzeltilen_arac = None
    if v3 and cagri["durum"] != "basarisiz" and (yeni := arac_adini_duzelt(cagri["arac"])):
        duzeltilen_arac, cagri["arac"] = cagri["arac"], yeni
    if v3 and isinstance(cagri["parametreler"], dict):
        # v3: isteğe bağlı parametrelere "yok" anlamında yazılan false/null/0/"" değerleri atılır
        cagri["parametreler"] = {a: d for a, d in cagri["parametreler"].items()
                                 if a == "ogrenci_id" or d not in (False, None, 0, "", "null", "none")}
    duzeltilen_ogrenci = None
    if (ogrenci_sabit and cagri["durum"] != "basarisiz" and isinstance(cagri["parametreler"], dict)
            and cagri["parametreler"].get("ogrenci_id") != ogrenci_id):
        duzeltilen_ogrenci = cagri["parametreler"].get("ogrenci_id")
        cagri["parametreler"] = {**cagri["parametreler"], "ogrenci_id": ogrenci_id}

    if cagri["durum"] == "basarisiz":
        sonuc = {"hata": "Model çıktısı araç çağrısı olarak okunamadı", "hata_turu": "bicim_hatasi"}
    elif cagri["arac"] in ("yok", "none", "null"):
        sonuc = {"bilgi": "Araç gerekmedi; cevap yalnızca yönetmelik maddelerine dayanacak."}
    else:
        sonuc = arac_cagir(cagri["arac"], dict(cagri["parametreler"]))

    cevap_sablonu, kural = (CEVAP_SISTEM_V3, karar_kurali_v3) if v3 else (CEVAP_SISTEM, karar_kurali)
    ham2, olcum2 = _sohbet(model, cevap_sablonu.format(
        maddeler=maddeler, arac=cagri["arac"], karar_kurali=kural(cagri["arac"], sonuc),
        sonuc=json.dumps(sonuc, ensure_ascii=False, indent=1)), soru, secenekler, CEVAP_ADIMI_MAKS_BELIRTEC)
    if v3 and _duz_metin_degil(ham2):
        # v3: model cevap yerine JSON/kod yazdıysa ya da boş döndüyse bir kez daha düz metin istenir
        ham2_yeni, olcum2 = _sohbet(model, cevap_sablonu.format(
            maddeler=maddeler, arac=cagri["arac"], karar_kurali=kural(cagri["arac"], sonuc),
            sonuc=json.dumps(sonuc, ensure_ascii=False, indent=1)),
            soru + "\n\n(Cevabını JSON değil, normal Türkçe cümlelerle yaz.)", secenekler, CEVAP_ADIMI_MAKS_BELIRTEC)
        yeniden_denemeler.append("cevap_adimi")
        if not _duz_metin_degil(ham2_yeni):
            ham2 = ham2_yeni

    return {
        "yonerge": yonerge,
        "duzeltilen_arac": duzeltilen_arac,
        "yeniden_denemeler": yeniden_denemeler,
        "model": model,
        "soru": soru,
        "ogrenci_id": ogrenci_id,
        "getirilen_parcalar": [p["id"] for p in parcalar],
        "arac_cikti_ham": ham1,
        "ayristirma": cagri["durum"],
        "arac": cagri["arac"],
        "parametreler": cagri["parametreler"],
        "arac_sonucu": sonuc,
        "duzeltilen_ogrenci_id": duzeltilen_ogrenci,
        "hata_turu": sonuc.get("hata_turu"),
        "cevap": ham2.strip(),
        "sure_arac_secimi_sn": olcum1["sure_sn"],
        "sure_toplam_sn": round(time.perf_counter() - t0, 3),
        "belirtecler": {"arac_adimi": olcum1, "cevap_adimi": olcum2},
    }


def model_bellegi(model: str) -> int | None:
    """Ollama'nın bildirdiği, modelin bellekte kapladığı alan (bayt)."""
    for m in ollama.ps().models:
        if m.model.startswith(model.split(":")[0]):
            return m.size
    return None
