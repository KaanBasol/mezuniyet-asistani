"""Sentetik öğrenci transkripti üretici.

Her öğrenci yarıyıl yarıyıl simüle edilir; her yarıyılda yönetmelik kurallarına göre ders seçer:
  * öncelik alt yarıyıl ve başarısız derslerdedir (Yönetmelik 21/3),
  * başarısız ders aynı dönem türünde (güz/bahar) tekrarlanır (21/9),
  * ön koşulu sağlanmayan ders alınmaz (20/1-c),
  * 1-2. yarıyılda 30, sonrasında en fazla 40 AKTS alınır (21/2, 21/3).
Notlar profilin not dağılımından çekilir. Üretilen transkript, profilin beklenen özelliğini
(ör. "ön koşul engeli var") hesaplama araçlarıyla doğrulanana kadar farklı tohumla yeniden üretilir.

Gerçek öğrenci verisi kullanılmaz (KVKK). Aynı tohum her zaman aynı veri kümesini üretir.
"""
import math
import random

from src.tools import hesaplama as h

HARFLER = ["AA", "BA", "BB", "CB", "CC", "DC", "DD", "FD", "FF"]
DAGILIMLAR = {  # harf ağırlıkları (HARFLER sırasıyla)
    "yuksek": [25, 25, 20, 15, 10, 3, 1, 0.5, 0.5],
    "orta":   [8, 12, 18, 20, 20, 10, 6, 3, 3],
    "dusuk":  [3, 5, 10, 15, 25, 18, 10, 6, 8],
    "sinirda_gecer": [0, 1, 2, 5, 22, 70, 0, 0, 0],  # hiç kalmaz ama ortalaması düşüktür
}
SON_YIL = 2026  # 2026-2027 güz yarıyılında olduğumuz varsayılır


def _donem(yariyil: int) -> str:
    return "guz" if yariyil % 2 == 1 else "bahar"


class OgrenciSimulasyonu:
    def __init__(self, mufredat, rng, dagilim, yariyil_sayisi, isletme=None, zorla=None):
        """
        isletme: None, 7 veya 8 — İşletmede Mesleki Eğitim'in alınacağı yarıyıl
        zorla:   {ders_kodu: [harf, harf, ...]} — dersin ilk denemelerinde verilecek notlar
        """
        self.m = mufredat
        self.dersler = h.ders_sozlugu(mufredat)
        self.rng = rng
        self.agirlik = DAGILIMLAR[dagilim]
        self.n = yariyil_sayisi
        self.zorla = {k: list(v) for k, v in (zorla or {}).items()}
        self.plan = self._ders_plani(isletme)  # {kod: hedef_yariyil}

    def _ders_plani(self, isletme):
        plan = {d["kod"]: d["yariyil"] for d in self.m["dersler"] if d["tur"] == "zorunlu"}
        havuz = lambda g: sorted(d["kod"] for d in self.m["dersler"] if d["secmeli_grup"] == g)
        for g in self.m["mezuniyet"]["secmeli_gereksinim"]:
            for kod in self.rng.sample(havuz(g["grup"]), g["ders_sayisi"]):
                plan[kod] = g["yariyil"]
        teknik_b = self.rng.sample(havuz("teknik_b"), 4 if isletme else 8)
        if isletme == 7:
            plan["BSM400"] = 7
            plan.update({k: 8 for k in teknik_b})
        elif isletme == 8:
            plan["BSM400"] = 8
            plan.update({k: 7 for k in teknik_b})
        else:
            plan.update({k: 7 for k in teknik_b[:4]})
            plan.update({k: 8 for k in teknik_b[4:]})
        return plan

    def _not(self, kod):
        if self.zorla.get(kod):
            return self.zorla[kod].pop(0)
        return self.rng.choices(HARFLER, weights=self.agirlik)[0]

    def calistir(self) -> list[dict]:
        kayitlar, gecilen = [], set()
        for yy in range(1, self.n + 1):
            donem = _donem(yy)
            adaylar = sorted(
                (k for k, hedef in self.plan.items()
                 if k not in gecilen and hedef <= yy and _donem(hedef) == donem
                 and all(o in gecilen for o in self.dersler[k]["on_kosul"])),
                key=lambda k: (self.plan[k], k))
            sinir = 30 if yy <= 2 else 40
            toplam = 0
            for kod in adaylar:
                akts = self.dersler[kod]["akts"]
                if toplam + akts > sinir:
                    continue
                toplam += akts
                harf = self._not(kod)
                kayitlar.append({"kod": kod, "yariyil": yy, "donem": donem,
                                 "akademik_yil": None, "harf": harf})
                if harf not in {"DD", "FD", "FF"}:
                    gecilen.add(kod)
        return kayitlar


def basari_durumu(harf: str) -> str:
    """Ölçme ve Değerlendirme Yönergesi Madde 10: AA–CC başarılı, DC koşullu başarılı, DD–FF başarısız."""
    if harf in h.KOSULLU_NOTLAR:
        return "Koşullu başarılı"
    return "Başarılı" if harf in h.BASARILI_NOTLAR else "Başarısız"


def ders_satiri_zenginlestir(d: dict, mufredat: dict) -> dict:
    """Transkript satırını TÜBİTAK formu 2.1'deki alanlarla düzenler:
    ders kodu, ders adı, AKTS, harf notu, dönem ve başarı durumu."""
    ders = h.ders_sozlugu(mufredat)[d["kod"]]
    return {"kod": d["kod"], "ad": ders["ad"], "akts": ders["akts"], "yariyil": d["yariyil"],
            "donem": d["donem"], "akademik_yil": d.get("akademik_yil"), "harf": d["harf"],
            "basari_durumu": basari_durumu(d["harf"])}


def transkript_olustur(ogrenci_id, profil, aciklama, mufredat, tohum, dagilim, yariyil_sayisi,
                       isletme=None, zorla=None) -> dict:
    rng = random.Random(tohum)
    dersler = OgrenciSimulasyonu(mufredat, rng, dagilim, yariyil_sayisi, isletme, zorla).calistir()
    giris = SON_YIL - math.ceil(yariyil_sayisi / 2)
    for d in dersler:
        y = giris + (d["yariyil"] - 1) // 2
        d["akademik_yil"] = f"{y}-{y + 1}"
    dersler = [ders_satiri_zenginlestir(d, mufredat) for d in dersler]
    return {"ogrenci_id": ogrenci_id, "profil": profil, "aciklama": aciklama,
            "program": mufredat["program"], "giris_yili": giris,
            "tamamlanan_yariyil": yariyil_sayisi, "dersler": dersler}


# ------------------------------------------------------------------ profil doğrulayıcıları

def _basarisiz(t, m):
    return h.basarisiz_dersler(t, m)["basarisiz_dersler"]


def _on_kosul_engeli(t, m):
    """Sıradaki yarıyıla kadarki derslerden ön koşulu sağlanmadığı için alınamayan var mı?"""
    son = h.son_notlar(t)
    for d in m["dersler"]:
        if (d["tur"] == "zorunlu" and d["on_kosul"] and d["kod"] not in son
                and d["yariyil"] <= t["tamamlanan_yariyil"] + 1
                and not h.on_kosul_kontrol(t, m, d["kod"])["alinabilir"]):
            return True
    return False


def _mez(t, m):
    return h.mezuniyet_kontrol(t, m)


# Her profil: (adet bilgisi, üretim ayarları listesi, doğrulama fonksiyonu)
# Ayar: (aciklama, dagilim, yariyil_sayisi, isletme, zorla)
PROFILLER = {
    "basarili": (
        [("2. sınıf başında, başarılı öğrenci", "yuksek", 2, None, None),
         ("2. sınıfı bitirmiş, başarılı öğrenci", "yuksek", 4, None, None),
         ("3. sınıf ortasında, başarılı öğrenci", "yuksek", 5, None, None),
         ("3. sınıfı bitirmiş, başarılı öğrenci", "yuksek", 6, None, None),
         ("4. sınıf ortasında, başarılı öğrenci", "yuksek", 7, None, None),
         ("1. sınıfı bitirmiş, ortalaması yüksek öğrenci", "yuksek", 2, None, None)],
        lambda t, m: not _basarisiz(t, m) and h.gno_hesapla(t, m)["ortalama"] >= 3.0),
    "basarisiz_dersli": (
        [("1. sınıf güzünde dersten kalmış öğrenci", "dusuk", 1, None, None),
         ("1. sınıfı bitirmiş, birkaç dersten kalmış öğrenci", "dusuk", 2, None, None),
         ("2. sınıf ortasında, kalan dersleri olan öğrenci", "orta", 3, None, None),
         ("2. sınıfı bitirmiş, kalan dersleri olan öğrenci", "orta", 4, None, None),
         ("3. sınıf ortasında, kalan dersleri olan öğrenci", "dusuk", 5, None, None),
         ("3. sınıfı bitirmiş, kalan dersleri olan öğrenci", "orta", 6, None, None)],
        lambda t, m: len(_basarisiz(t, m)) >= 1),
    "eksik_akts": (
        [("8 yarıyılı bitirmiş, mezuniyet için AKTS eksiği olan öğrenci", "dusuk", 8, None, None),
         ("8 yarıyılı bitirmiş, çok sayıda eksik dersi olan öğrenci", "dusuk", 8, None, None),
         ("Uzatmaya kalmış (9. yarıyıl), AKTS eksiği olan öğrenci", "dusuk", 9, None, None),
         ("Uzatmaya kalmış (9. yarıyıl), işletmede eğitim almış öğrenci", "dusuk", 9, 7, None),
         ("Uzatmaya kalmış (10. yarıyıl), AKTS eksiği olan öğrenci", "dusuk", 10, None, None),
         ("4. sınıf ortasında, geriden gelen öğrenci", "dusuk", 7, None, None)],
        lambda t, m: _mez(t, m)["kalan_akts"] > 0 and t["tamamlanan_yariyil"] >= 7),
    "on_kosul": (
        [("Matematik I'den kalmış, Diferansiyel Denklemler'i alamayan öğrenci", "orta", 2, None,
          {"MAT195": ["FF"]}),
         ("Programlama Dilleri II'den kalmış, Data Structures'ı alamayan öğrenci", "orta", 2, None,
          {"BSM104": ["FD"]}),
         ("Devre Analizi'nden iki kez kalmış, Elektronik Devreler'i alamayan öğrenci", "orta", 5, None,
          {"BSM205": ["DD", "FF"]}),
         ("Lineer Cebir'den kalmış, Numerical Analysis'i alamayan öğrenci", "orta", 4, None,
          {"MAT198": ["FF"]}),
         ("Mantık Devreleri'nden iki kez kalmış, Bilgisayar Mimarisi'ni alamayan öğrenci", "orta", 5, None,
          {"BSM203": ["FF", "FD"]}),
         ("1-2. sınıftan kalan dersi olduğu için Bitirme Projesi I'i alamayan öğrenci", "orta", 6, None,
          {"FIZ196": ["FF", "FF", "DD"]})],
        _on_kosul_engeli),
    "mezuniyet": (
        [("Tüm koşulları sağlamış, mezun olabilecek öğrenci", "yuksek", 8, None, None),
         ("İşletmede Mesleki Eğitim ile mezun olabilecek öğrenci", "orta", 8, 8, None),
         ("Ortalaması 2,00'nin altında kalan, dersleri tamam öğrenci", "sinirda_gecer", 8, None, None),
         ("Son dönemde tek dersten kalmış öğrenci", "yuksek", 8, None, {"BSM488": ["FF"]}),
         ("7. yarıyılda, son döneminde mezun olabilecek öğrenci", "orta", 7, 7, None),
         ("Uzatmada son derslerini tamamlayıp mezun olabilecek öğrenci", "orta", 9, None, None)],
        None),  # mezuniyet profilinde her öğrenci için ayrı doğrulama aşağıda
}

MEZUNIYET_DOGRULAMA = [
    lambda t, m: _mez(t, m)["mezun_olabilir"],
    lambda t, m: _mez(t, m)["mezun_olabilir"] and any(d["kod"] == "BSM400" for d in t["dersler"]),
    lambda t, m: len(_mez(t, m)["nedenler"]) == 1 and _mez(t, m)["nedenler"][0].startswith("GANO "),
    lambda t, m: [d["kod"] for d in _mez(t, m)["eksik_zorunlu_dersler"]] == ["BSM488"]
                 and not _mez(t, m)["eksik_secmeli_gruplari"],
    lambda t, m: not _mez(t, m)["mezun_olabilir"] and _mez(t, m)["kalan_akts"] <= 30
                 and not _mez(t, m)["eksik_zorunlu_dersler"][:-1],  # yalnızca 8. yarıyıl dersi kalmış
    lambda t, m: _mez(t, m)["mezun_olabilir"],
]


def veri_kumesi_uret(mufredat, ana_tohum=2209, deneme_siniri=2000) -> list[dict]:
    transkriptler, no = [], 1
    for profil, (ayarlar, dogrula) in PROFILLER.items():
        for i, (aciklama, dagilim, yy, isletme, zorla) in enumerate(ayarlar):
            kontrol = dogrula or MEZUNIYET_DOGRULAMA[i]
            for deneme in range(deneme_siniri):
                tohum = ana_tohum * 100_000 + no * 1_000 + deneme
                t = transkript_olustur(f"S{no:03d}", profil, aciklama, mufredat, tohum,
                                       dagilim, yy, isletme, zorla)
                son_yy_aktif = any(d["yariyil"] == yy for d in t["dersler"])
                if son_yy_aktif and kontrol(t, mufredat):
                    t["uretim_tohumu"] = tohum
                    break
            else:
                raise RuntimeError(f"{profil}/{aciklama}: {deneme_siniri} denemede uygun transkript üretilemedi")
            transkriptler.append(t)
            no += 1
    return transkriptler
