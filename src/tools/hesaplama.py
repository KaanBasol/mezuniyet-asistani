"""Doğrulanabilir hesaplama araçları.

Dil modeli bu fonksiyonları "araç" olarak çağırır; hesabı model değil Python yapar.
Tüm fonksiyonlar saf (yan etkisiz) fonksiyonlardır: transkript ve müfredat sözlüğü alır,
sonucu ve dayandığı yönetmelik maddesini içeren bir sözlük döndürür.

Transkript formatı için bkz. data/transcripts/ornek_S000.json
"""
from decimal import ROUND_HALF_UP, Decimal

from .kurallar import (BASARILI_NOTLAR, BASARISIZ_NOTLAR, GECERLI_NOTLAR, HARF_KATSAYI,
                       KAYNAK, KOSULLU_NOTLAR, MAX_DONEM_AKTS, MAX_DONEM_AKTS_MEZUNIYET,
                       MEZUNIYET_MIN_GNO, MIN_DONEM_AKTS, UST_YARIYIL_MIN_GNO)


class AracHatasi(ValueError):
    """Geçersiz parametre (bilinmeyen ders kodu, geçersiz not vb.)."""


# ---------------------------------------------------------------- yardımcılar

def ders_sozlugu(mufredat: dict) -> dict:
    return {d["kod"]: d for d in mufredat["dersler"]}


def son_notlar(transkript: dict) -> dict:
    """Her ders için en son alınan notu döndürür (Yönetmelik 21/14: tekrarda son not geçerlidir)."""
    son = {}
    for kayit in transkript["dersler"]:
        if kayit["harf"] not in GECERLI_NOTLAR:
            raise AracHatasi(f"Geçersiz harf notu: {kayit['harf']} ({kayit['kod']})")
        onceki = son.get(kayit["kod"])
        if onceki is None or kayit["yariyil"] >= onceki["yariyil"]:
            son[kayit["kod"]] = kayit
    return son


def _gecti(harf: str) -> bool:
    """AA–CC başarılı, DC koşullu başarılı: ikisi de dersi tamamlanmış sayar."""
    return harf in BASARILI_NOTLAR or harf in KOSULLU_NOTLAR


def _yuvarla(deger: Decimal) -> float:
    """Yönetmelik 26/2: üçüncü hane 5 veya büyükse ikinci hane bir artırılır."""
    return float(deger.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _ders_bul(dersler: dict, kod: str) -> dict:
    kod = kod.strip().upper()
    if kod not in dersler:
        raise AracHatasi(f"Müfredatta bulunmayan ders kodu: {kod}")
    return dersler[kod]


# ---------------------------------------------------------------- araçlar

def gno_hesapla(transkript: dict, mufredat: dict, yariyil: int | None = None) -> dict:
    """Genel ağırlıklı not ortalaması (GANO) veya verilen yarıyılın ortalamasını (YANO) hesaplar.

    Ağırlık olarak dersin AKTS değeri kullanılır.
    """
    dersler = ders_sozlugu(mufredat)
    if yariyil is None:
        kayitlar = list(son_notlar(transkript).values())
    else:
        kayitlar = [k for k in transkript["dersler"] if k["yariyil"] == yariyil]
        if not kayitlar:
            raise AracHatasi(f"{yariyil}. yarıyılda alınmış ders yok")

    toplam_akts, toplam_puan = 0, Decimal(0)
    for k in kayitlar:
        akts = _ders_bul(dersler, k["kod"])["akts"]
        toplam_akts += akts
        toplam_puan += Decimal(akts) * Decimal(str(HARF_KATSAYI[k["harf"]]))

    ort = _yuvarla(toplam_puan / toplam_akts) if toplam_akts else 0.0
    return {
        "tur": "GANO" if yariyil is None else f"{yariyil}. yarıyıl ortalaması",
        "ortalama": ort,
        "hesaba_katilan_akts": toplam_akts,
        "ders_sayisi": len(kayitlar),
        "kaynak": KAYNAK["gno"],
    }


def akts_durumu(transkript: dict, mufredat: dict) -> dict:
    """Tamamlanan (başarılı + koşullu başarılı) ve mezuniyet için kalan AKTS'yi hesaplar."""
    dersler = ders_sozlugu(mufredat)
    gerekli = mufredat["mezuniyet"]["toplam_akts"]
    tamamlanan = sum(_ders_bul(dersler, kod)["akts"]
                     for kod, k in son_notlar(transkript).items() if _gecti(k["harf"]))
    return {
        "tamamlanan_akts": tamamlanan,
        "mezuniyet_icin_gereken_akts": gerekli,
        "kalan_akts": max(gerekli - tamamlanan, 0),
        "kaynak": KAYNAK["mezuniyet"],
    }


def basarisiz_dersler(transkript: dict, mufredat: dict) -> dict:
    """Başarısız dersleri (DD, FD, FF, F1, F2) ve koşullu geçilen (DC) dersleri listeler."""
    dersler = ders_sozlugu(mufredat)
    basarisiz, kosullu = [], []
    for kod, k in sorted(son_notlar(transkript).items()):
        d = _ders_bul(dersler, kod)
        bilgi = {"kod": kod, "ad": d["ad"], "akts": d["akts"], "harf": k["harf"],
                 "son_alindigi_yariyil": k["yariyil"]}
        if k["harf"] in BASARISIZ_NOTLAR:
            bilgi["tekrar_donemi"] = "güz" if k["donem"] == "guz" else "bahar"
            basarisiz.append(bilgi)
        elif k["harf"] in KOSULLU_NOTLAR:
            kosullu.append(bilgi)
    gno = gno_hesapla(transkript, mufredat)["ortalama"]
    return {
        "basarisiz_dersler": basarisiz,
        "kosullu_gecilen_dersler": kosullu,
        "gano": gno,
        "dc_tekrari_gerekli": gno < MEZUNIYET_MIN_GNO and bool(kosullu),
        "kaynak": KAYNAK["tekrar"] + "; " + KAYNAK["harf"],
    }


def on_kosul_kontrol(transkript: dict, mufredat: dict, ders_kodu: str) -> dict:
    """Bir dersin ön koşullarının sağlanıp sağlanmadığını kontrol eder."""
    dersler = ders_sozlugu(mufredat)
    ders = _ders_bul(dersler, ders_kodu)
    notlar = son_notlar(transkript)
    eksik = [{"kod": o, "ad": dersler[o]["ad"],
              "durum": notlar[o]["harf"] if o in notlar else "alınmadı"}
             for o in ders["on_kosul"] if not (o in notlar and _gecti(notlar[o]["harf"]))]
    return {
        "ders": f"{ders['kod']} - {ders['ad']}",
        "on_kosullar": ders["on_kosul"],
        "alinabilir": not eksik,
        "eksik_on_kosullar": eksik,
        "kaynak": KAYNAK["on_kosul"],
    }


SECMELI_GRUP_ADLARI = {
    "teknik_a_guz": "güz dönemi teknik seçmeli (A)", "teknik_a_bahar": "bahar dönemi teknik seçmeli (A)",
    "sosyal_guz": "güz dönemi sosyal seçmeli", "sosyal_bahar": "bahar dönemi sosyal seçmeli",
    "teknik_b": "teknik seçmeli (B)", "isletme": "işletmede mesleki eğitim",
}


def mezuniyet_kontrol(transkript: dict, mufredat: dict) -> dict:
    """Öğrencinin mezuniyet koşullarını (zorunlu dersler, seçmeliler, AKTS, GANO) kontrol eder."""
    dersler = ders_sozlugu(mufredat)
    notlar = son_notlar(transkript)
    gecilen = {kod for kod, k in notlar.items() if _gecti(k["harf"])}
    mez = mufredat["mezuniyet"]

    eksik_zorunlu = [{"kod": d["kod"], "ad": d["ad"], "yariyil": d["yariyil"],
                      "durum": notlar[d["kod"]]["harf"] if d["kod"] in notlar else "alınmadı"}
                     for d in mufredat["dersler"] if d["tur"] == "zorunlu" and d["kod"] not in gecilen]

    def grupta_gecilen(grup):
        return [k for k in gecilen if dersler[k]["secmeli_grup"] == grup]

    eksik_secmeli = []
    for g in mez["secmeli_gereksinim"]:
        n = len(grupta_gecilen(g["grup"]))
        if n < g["ders_sayisi"]:
            eksik_secmeli.append({"grup": g["grup"], "gereken": g["ders_sayisi"], "gecilen": n,
                                  "eksik": g["ders_sayisi"] - n})
    isletme = "BSM400" in gecilen
    teknik_b_gereken = 4 if isletme else 8
    n_b = len(grupta_gecilen("teknik_b"))
    if n_b < teknik_b_gereken:
        eksik_secmeli.append({"grup": "teknik_b", "gereken": teknik_b_gereken, "gecilen": n_b,
                              "eksik": teknik_b_gereken - n_b,
                              "not": "İşletmede Mesleki Eğitim (BSM400) alındı" if isletme
                              else "BSM400 alınmadıysa 8, alındıysa 4 teknik seçmeli (B) gerekir"})

    akts = akts_durumu(transkript, mufredat)
    gno = gno_hesapla(transkript, mufredat)["ortalama"]
    nedenler = []
    if eksik_zorunlu:
        def _ders(d):
            durum = "hiç alınmadı" if d["durum"] == "alınmadı" else f"notu {d['durum']}"
            return f"{d['kod']} {d['ad']} ({durum})"
        ilk = ", ".join(_ders(d) for d in eksik_zorunlu[:3])
        devam = f" ve {len(eksik_zorunlu) - 3} ders daha" if len(eksik_zorunlu) > 3 else ""
        nedenler.append(f"{len(eksik_zorunlu)} zorunlu ders henüz başarılmadı: {ilk}{devam}")
    if eksik_secmeli:
        gruplar = ", ".join(f"{SECMELI_GRUP_ADLARI.get(e['grup'], e['grup'])} grubundan {e['eksik']} ders"
                            for e in eksik_secmeli)
        nedenler.append(f"Seçmeli ders eksiği var: {gruplar}")
    if akts["kalan_akts"] > 0:
        nedenler.append(f"Toplam {akts['tamamlanan_akts']} AKTS tamamlandı; mezuniyet için "
                        f"{akts['mezuniyet_icin_gereken_akts']} AKTS gerekir, {akts['kalan_akts']} AKTS eksik")
    if gno < MEZUNIYET_MIN_GNO:
        nedenler.append(f"GANO {gno:.2f}; mezuniyet için en az {MEZUNIYET_MIN_GNO:.2f} olmalı")

    return {
        "mezun_olabilir": not nedenler,
        "nedenler": nedenler,
        "gano": gno,
        "tamamlanan_akts": akts["tamamlanan_akts"],
        "kalan_akts": akts["kalan_akts"],
        "eksik_zorunlu_dersler": eksik_zorunlu,
        "eksik_secmeli_gruplari": eksik_secmeli,
        "kaynak": KAYNAK["mezuniyet"],
    }


def ders_yuku_kontrol(transkript: dict, mufredat: dict, ders_kodlari: list[str]) -> dict:
    """Bir sonraki dönem için planlanan ders listesinin kurallara uygunluğunu kontrol eder."""
    dersler = ders_sozlugu(mufredat)
    secilen = [_ders_bul(dersler, k) for k in ders_kodlari]
    notlar = son_notlar(transkript)
    sonraki_yariyil = transkript["tamamlanan_yariyil"] + 1
    gno = gno_hesapla(transkript, mufredat)["ortalama"] if transkript["dersler"] else 0.0
    basarisiz_var = any(k["harf"] in BASARISIZ_NOTLAR for k in notlar.values())
    kalan = akts_durumu(transkript, mufredat)["kalan_akts"]
    toplam = sum(d["akts"] for d in secilen)

    sorunlar, uyarilar = [], []

    # Üst sınır (21/3, 21/7)
    if sonraki_yariyil <= 2:
        ust_sinir = MIN_DONEM_AKTS
    elif kalan <= 2 * MAX_DONEM_AKTS_MEZUNIYET:
        ust_sinir = MAX_DONEM_AKTS_MEZUNIYET
        uyarilar.append("Mezuniyete iki yarıyıl kaldığı için 50 AKTS'ye kadar ders alınabilir; "
                        "bu durum yönetim kurulu kararı gerektirir (Madde 21/7).")
    else:
        ust_sinir = MAX_DONEM_AKTS
    if toplam > ust_sinir:
        sorunlar.append(f"Toplam {toplam} AKTS, üst sınır {ust_sinir} AKTS")
    if sonraki_yariyil >= 3 and toplam < MIN_DONEM_AKTS and toplam < kalan:
        uyarilar.append(f"Toplam {toplam} AKTS, en az {MIN_DONEM_AKTS} AKTS alınması gerekir (Madde 21/3)")

    for d in secilen:
        k = notlar.get(d["kod"])
        if k and k["harf"] in BASARILI_NOTLAR:
            sorunlar.append(f"{d['kod']} zaten {k['harf']} ile geçilmiş")
        onk = on_kosul_kontrol(transkript, mufredat, d["kod"])
        if not onk["alinabilir"]:
            eksikler = ", ".join(e["kod"] for e in onk["eksik_on_kosullar"])
            sorunlar.append(f"{d['kod']} için ön koşul sağlanmıyor: {eksikler}")
        # Üst yarıyıldan ders (21/4)
        if d["yariyil"] and d["yariyil"] > sonraki_yariyil:
            if gno < UST_YARIYIL_MIN_GNO or basarisiz_var:
                sorunlar.append(f"{d['kod']} üst yarıyıl ({d['yariyil']}.) dersi; bunun için GANO ≥ "
                                f"{UST_YARIYIL_MIN_GNO:.2f} ve başarısız ders olmaması gerekir")

    # Başarısız alt yarıyıl derslerine öncelik (21/3)
    secilen_kodlar = {d["kod"] for d in secilen}
    sonraki_donem = "guz" if sonraki_yariyil % 2 == 1 else "bahar"
    for kod, k in notlar.items():
        if k["harf"] in BASARISIZ_NOTLAR and k["donem"] == sonraki_donem and kod not in secilen_kodlar:
            uyarilar.append(f"Başarısız olunan {kod} bu dönem açılıyor ve listede yok; "
                            f"önce alt yarıyıl dersleri alınmalıdır (Madde 21/3, 21/9)")

    return {
        "uygun": not sorunlar,
        "toplam_akts": toplam,
        "ust_sinir_akts": ust_sinir,
        "planlanan_yariyil": sonraki_yariyil,
        "sorunlar": sorunlar,
        "uyarilar": uyarilar,
        "kaynak": KAYNAK["ders_yuku"],
    }
