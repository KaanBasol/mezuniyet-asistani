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
            secenekler: dict | None = None, ogrenci_sabit: bool = False) -> dict:
    """Bir soruyu uçtan uca işler ve deney için gereken her şeyi kayıt olarak döndürür.

    parcalar: RAG ile önceden getirilmiş yönetmelik parçaları (tüm modellere aynısı verilir).
    secenekler: Ollama üretim ayarları (sıcaklık, tohum vb.); verilmezse SECENEKLER.
    ogrenci_sabit: Uygulamada True. Öğrenci yalnızca kendi verisine erişebilsin diye modelin yazdığı
        ogrenci_id, oturumdaki öğrencinin numarasıyla değiştirilir (gizlilik önlemi). Deneyde False:
        modelin yazdığı parametre olduğu gibi kullanılır ve hatalı_parametre olarak ölçülür.
    """
    maddeler = maddeleri_bicimle(parcalar)
    t0 = time.perf_counter()

    ham1, olcum1 = _sohbet(model, ARAC_SISTEM.format(araclar=_arac_listesi(), maddeler=maddeler,
                                                     ogrenci_id=ogrenci_id), soru, secenekler,
                           ARAC_ADIMI_MAKS_BELIRTEC)
    cagri = arac_cagrisini_ayristir(ham1)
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

    ham2, olcum2 = _sohbet(model, CEVAP_SISTEM.format(
        maddeler=maddeler, arac=cagri["arac"], karar_kurali=karar_kurali(cagri["arac"], sonuc),
        sonuc=json.dumps(sonuc, ensure_ascii=False, indent=1)), soru, secenekler, CEVAP_ADIMI_MAKS_BELIRTEC)

    return {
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
