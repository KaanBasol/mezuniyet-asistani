"""50 test senaryosunu üretir: data/scenarios/senaryolar.json

TÜBİTAK formu (2.1, 2.5): beş kategoride onar senaryo. Her senaryo; öğrenci sorusu, ilgili transkript,
uygulanması gereken yönetmelik maddeleri, beklenen araç çağrısı ve doğru sonuç alanlarından oluşur.
Doğru sonuç (referans) test edilmiş Python araçlarıyla hesaplanır; elle yazılmaz.
Model cevabının doğruluğu, referanstan otomatik türetilen "cevap kontrolleri" ile puanlanır.

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\uret_senaryolar.py
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.tools.arac_tanimlari import arac_cagir  # noqa: E402

AKTS, GNO, ONK, MEZ, COK = ("AKTS ve ders yükü", "GNO ve başarısız dersler", "Ders ön koşulları",
                            "Mezuniyet koşulları", "Birden fazla kuralın birlikte uygulanması")

MADDELER = {
    "akts_durumu": ["mezuniyet:4", "yonetmelik:29"],
    "ders_yuku_kontrol": ["yonetmelik:21"],
    "gno_hesapla": ["yonetmelik:26"],
    "basarisiz_dersler": ["olcme:10", "yonetmelik:21"],
    "on_kosul_kontrol": ["yonetmelik:20"],
    "mezuniyet_kontrol": ["yonetmelik:29", "olcme:11", "mezuniyet:4"],
}

# (kategori, öğrenci, soru, araç, ek parametreler, odak alanı)
TANIMLAR = [
    # ---------------------------------------------------------------- 1. AKTS ve ders yükü
    (AKTS, "S002", "Şu ana kadar toplam kaç AKTS tamamladım?", "akts_durumu", {}, "tamamlanan"),
    (AKTS, "S013", "Mezun olabilmem için kaç AKTS'im eksik?", "akts_durumu", {}, "kalan"),
    (AKTS, "S005", "Mezuniyete daha kaç AKTS kaldı?", "akts_durumu", {}, "kalan"),
    (AKTS, "S018", "Mezuniyet için daha kaç AKTS kredisi toplamam gerekiyor?", "akts_durumu", {}, "kalan"),
    (AKTS, "S009", "Gelecek dönem FIZ196, AIT182, BSM204, BSM206, CPE210 ve CPE212 derslerini almak istiyorum, "
                   "ders yüküm uygun mu?", "ders_yuku_kontrol",
     {"ders_kodlari": ["FIZ196", "AIT182", "BSM204", "BSM206", "CPE210", "CPE212"]}, None),
    (AKTS, "S004", "Gelecek dönem BSM485, BSM487, BSM404, BSM405, BSM406 ve BSM407 derslerini alabilir miyim?",
     "ders_yuku_kontrol", {"ders_kodlari": ["BSM485", "BSM487", "BSM404", "BSM405", "BSM406", "BSM407"]}, None),
    (AKTS, "S004", "Gelecek dönem BSM485, BSM487, BSM404, BSM405, BSM406, BSM407, BSM408, BSM409, BSM410, BSM411 "
                   "ve BSM412 derslerinin hepsini birden alabilir miyim?", "ders_yuku_kontrol",
     {"ders_kodlari": ["BSM485", "BSM487", "BSM404", "BSM405", "BSM406", "BSM407", "BSM408", "BSM409", "BSM410",
                       "BSM411", "BSM412"]},
     None),
    (AKTS, "S010", "Gelecek dönem BSM323, BSM385, CEC315, CPE305, OMD305, CPE309 ve CPE311 derslerini seçtim, "
                   "AKTS sınırına uygun mu?", "ders_yuku_kontrol",
     {"ders_kodlari": ["BSM323", "BSM385", "CEC315", "CPE305", "OMD305", "CPE309", "CPE311"]}, None),
    (AKTS, "S003", "Ortalamam yüksek; gelecek dönem 6. yarıyıl derslerine ek olarak üst sınıftan BSM485 Staj II "
                   "dersini de alabilir miyim? Planım BSM302, BSM304, CPE306, OMD306, OMD312, CPE308, CPE310 ve BSM485.",
     "ders_yuku_kontrol",
     {"ders_kodlari": ["BSM302", "BSM304", "CPE306", "OMD306", "OMD312", "CPE308", "CPE310", "BSM485"]}, None),
    (AKTS, "S007", "Şimdiye kadar kaç AKTS kazandım?", "akts_durumu", {}, "tamamlanan"),

    # ---------------------------------------------------------------- 2. GNO ve başarısız dersler
    (GNO, "S011", "Genel not ortalamam kaç?", "gno_hesapla", {}, None),
    (GNO, "S001", "GANO'mu öğrenebilir miyim?", "gno_hesapla", {}, None),
    (GNO, "S014", "Ağırlıklı genel not ortalamam nedir?", "gno_hesapla", {}, None),
    (GNO, "S008", "Ortalamam kaç oldu?", "gno_hesapla", {}, None),
    (GNO, "S002", "3. yarıyıldaki dönem ortalamam kaçtı?", "gno_hesapla", {"yariyil": 3}, None),
    (GNO, "S027", "Genel ağırlıklı not ortalamamı hesaplar mısın?", "gno_hesapla", {}, None),
    (GNO, "S012", "Hangi derslerden kaldım ve bunları hangi dönem tekrar almalıyım?", "basarisiz_dersler", {}, None),
    (GNO, "S008", "Başarısız olduğum dersler hangileri?", "basarisiz_dersler", {}, None),
    (GNO, "S021", "Kaldığım dersleri listeler misin?", "basarisiz_dersler", {}, None),
    (GNO, "S027", "Ortalamamı 2,00'ye yükseltmek için hangi dersleri tekrar almam gerekiyor?",
     "basarisiz_dersler", {}, "dc"),

    # ---------------------------------------------------------------- 3. Ders ön koşulları
    (ONK, "S019", "Diferansiyel Denklemler (MAT289) dersini alabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "MAT289"}, None),
    (ONK, "S020", "Data Structures (CPE209) dersine kayıt olabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "CPE209"}, None),
    (ONK, "S021", "Elektronik Devreler (BSM208) dersini alabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "BSM208"}, None),
    (ONK, "S022", "Numerical Analysis (CEC315) dersini seçmem için bir engel var mı?", "on_kosul_kontrol",
     {"ders_kodu": "CEC315"}, None),
    (ONK, "S023", "Bilgisayar Mimarisi (BSM304) dersini alabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "BSM304"}, None),
    (ONK, "S024", "Bitirme Projesi I (BSM487) dersine başlayabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "BSM487"}, None),
    (ONK, "S002", "CPE209 Data Structures dersinin ön koşulunu sağlıyor muyum?", "on_kosul_kontrol",
     {"ders_kodu": "CPE209"}, None),
    (ONK, "S010", "BSM304 dersini alabilmem için ön koşul var mı, sağlıyor muyum?", "on_kosul_kontrol",
     {"ders_kodu": "BSM304"}, None),
    (ONK, "S003", "Bitirme Projesi I dersini (BSM487) alabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "BSM487"}, None),
    (ONK, "S009", "MAT289 Diferansiyel Denklemler dersini alabilir miyim?", "on_kosul_kontrol",
     {"ders_kodu": "MAT289"}, None),

    # ---------------------------------------------------------------- 4. Mezuniyet koşulları
    (MEZ, "S025", "Mezun olabilir miyim?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S026", "Mezuniyet koşullarını sağlıyor muyum?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S027", "Bu dönem sonunda mezun olabilecek miyim?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S028", "Mezun olmaya hak kazandım mı?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S029", "Mezun olabilmek için durumum nedir?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S030", "Diploma almaya hak kazandım mı?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S013", "Mezun olabiliyor muyum?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S016", "Mezuniyet şartlarını tamamladım mı?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S017", "Mezun olmam için her şey tamam mı?", "mezuniyet_kontrol", {}, None),
    (MEZ, "S005", "Şu an mezun olabilir miyim?", "mezuniyet_kontrol", {}, None),

    # ---------------------------------------------------------------- 5. Birden fazla kural
    (COK, "S027", "Bütün derslerimi geçtim ama mezun olamayacağımı söylediler, neden?", "mezuniyet_kontrol", {}, "neden"),
    (COK, "S014", "Mezun olmak için hem AKTS hem not ortalaması açısından durumum nedir?", "mezuniyet_kontrol", {},
     "neden"),
    (COK, "S021", "Gelecek dönem BSM208, BSM205, BSM204 ve CPE210 derslerini almak istiyorum, olur mu?",
     "ders_yuku_kontrol", {"ders_kodlari": ["BSM208", "BSM205", "BSM204", "CPE210"]}, None),
    (COK, "S023", "Gelecek dönem BSM302, BSM304, CPE306 ve OMD306 derslerini alacağım, bir sorun var mı?",
     "ders_yuku_kontrol", {"ders_kodlari": ["BSM302", "BSM304", "CPE306", "OMD306"]}, None),
    (COK, "S010", "Ortalamam 2,50; gelecek dönem BSM323, CPE305, CEC315 derslerinin yanında üst sınıftan "
                  "BSM485 ve BSM487 derslerini de alabilir miyim?", "ders_yuku_kontrol",
     {"ders_kodlari": ["BSM323", "CPE305", "CEC315", "BSM485", "BSM487"]}, None),
    (COK, "S016", "Uzatmadayım, gelecek dönem kalan OMD306 dersimi alırsam mezun olabilir miyim? Ders yüküm uygun mu?",
     "ders_yuku_kontrol", {"ders_kodlari": ["OMD306"]}, None),
    (COK, "S017", "Gelecek dönem BSM487 ve BSM406 derslerini alabilir miyim?", "ders_yuku_kontrol",
     {"ders_kodlari": ["BSM487", "BSM406"]}, None),
    (COK, "S028", "Bitirme Projesi II'den kaldım; mezun olmak için neyi tamamlamam gerekiyor?", "mezuniyet_kontrol",
     {}, "neden"),
    (COK, "S029", "Mezun olabilmem için hangi ders ve seçmelileri tamamlamam gerekiyor?", "mezuniyet_kontrol", {},
     "neden"),
    (COK, "S011", "Gelecek dönem CEC118, CPE212, BSM302, CPE306, OMD306 ve OMD312 derslerini almak istiyorum; "
                  "kaldığım dersler ve AKTS sınırı açısından uygun mu?", "ders_yuku_kontrol",
     {"ders_kodlari": ["CEC118", "CPE212", "BSM302", "CPE306", "OMD306", "OMD312"]}, None),
]

# Türkçe olumsuzluk ekleri (-ma/-me, -amaz/-emez) için kökler; ilk sürüm "mezun olmamaktan",
# "tamamlamadı" gibi doğru cevapları kaçırdığı için genişletildi (deney sonrası puanlayıcı denetimi).
OLUMSUZ = (r"(hayır|olamaz|olamıyor|olamayacak|olmama|alamaz|alamıyor|alamayacak|uygun değil|uygun olmayan|"
           r"mümkün değil|sağlamıyor|sağlanmıyor|sağlamad|sağlanmad|tamamlanmamış|tamamlamad|tamamlanmad|"
           r"karşılamıyor|karşılanmıyor|kazanamad|hak kazanmad|\bno\b)")
OLUMLU = r"(evet|olabilir|alabilir|uygundur|uygun|sağlıyor|sağlanıyor|hak kazand|mümkün)"


def _sayi(x) -> str:
    """2.13 -> '2[.,]13' (cevapta 2.13 veya 2,13 yazılabilir)."""
    s = f"{x:.2f}" if isinstance(x, float) else str(x)
    return s.replace(".", "[.,]")


def kontroller_uret(arac: str, sonuc: dict, odak) -> list[dict]:
    """Referans sonuçtan, model cevabında bulunması gereken olguları üretir."""
    k = []
    if arac == "gno_hesapla":
        k.append({"tur": "icerir", "desen": _sayi(sonuc["ortalama"]), "aciklama": f"ortalama {sonuc['ortalama']}"})
    elif arac == "akts_durumu":
        deger = sonuc["tamamlanan_akts"] if odak == "tamamlanan" else sonuc["kalan_akts"]
        k.append({"tur": "icerir", "desen": rf"\b{deger}\b", "aciklama": f"{odak} AKTS = {deger}"})
    elif arac == "basarisiz_dersler":
        if odak == "dc":
            for d in sonuc["kosullu_gecilen_dersler"][:3]:
                k.append({"tur": "icerir", "desen": d["kod"], "aciklama": f"DC dersi {d['kod']}"})
        else:
            for d in sonuc["basarisiz_dersler"]:
                k.append({"tur": "icerir", "desen": d["kod"], "aciklama": f"başarısız ders {d['kod']}"})
    elif arac == "on_kosul_kontrol":
        k.append({"tur": "olumlu" if sonuc["alinabilir"] else "olumsuz",
                  "aciklama": "alınabilir" if sonuc["alinabilir"] else "alınamaz"})
        for e in sonuc["eksik_on_kosullar"][:2]:
            k.append({"tur": "icerir", "desen": e["kod"], "aciklama": f"eksik ön koşul {e['kod']}"})
    elif arac == "mezuniyet_kontrol":
        k.append({"tur": "olumlu" if sonuc["mezun_olabilir"] else "olumsuz",
                  "aciklama": "mezun olabilir" if sonuc["mezun_olabilir"] else "mezun olamaz"})
        if odak == "neden" and not sonuc["mezun_olabilir"]:
            if sonuc["gano"] < 2.0:
                k.append({"tur": "icerir", "desen": _sayi(sonuc["gano"]), "aciklama": f"GANO {sonuc['gano']}"})
            for d in sonuc["eksik_zorunlu_dersler"][:2]:
                k.append({"tur": "icerir", "desen": d["kod"], "aciklama": f"eksik ders {d['kod']}"})
            if sonuc["kalan_akts"] and not sonuc["eksik_zorunlu_dersler"]:
                k.append({"tur": "icerir", "desen": rf"\b{sonuc['kalan_akts']}\b",
                          "aciklama": f"kalan AKTS {sonuc['kalan_akts']}"})
    elif arac == "ders_yuku_kontrol":
        k.append({"tur": "olumlu" if sonuc["uygun"] else "olumsuz",
                  "aciklama": "plan uygun" if sonuc["uygun"] else "plan uygun değil"})
        for s in sonuc["sorunlar"][:2]:
            kod = s.split()[0] if s[:3].isalpha() and s[3:6].isdigit() else None
            if kod:
                k.append({"tur": "icerir", "desen": kod, "aciklama": s})
    return k


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    senaryolar = []
    for i, (kat, ogr, soru, arac, ek, odak) in enumerate(TANIMLAR, 1):
        params = {"ogrenci_id": ogr, **ek}
        sonuc = arac_cagir(arac, params)
        assert "hata" not in sonuc, (i, sonuc)
        senaryolar.append({
            "id": f"SNR{i:02d}", "kategori": kat, "ogrenci_id": ogr, "soru": soru,
            "ilgili_maddeler": MADDELER[arac] + (["yonetmelik:20"] if arac == "ders_yuku_kontrol" and any(
                "ön koşul" in s for s in sonuc.get("sorunlar", [])) else []),
            "beklenen_arac": arac, "beklenen_parametreler": params,
            "dogru_sonuc": sonuc, "cevap_kontrolleri": kontroller_uret(arac, sonuc, odak),
        })
    kat_sayisi = {}
    for s in senaryolar:
        kat_sayisi[s["kategori"]] = kat_sayisi.get(s["kategori"], 0) + 1
    assert len(senaryolar) == 50 and set(kat_sayisi.values()) == {10}, kat_sayisi

    cikti = KOK / "data/scenarios/senaryolar.json"
    cikti.write_text(json.dumps({"olumlu_deseni": OLUMLU, "olumsuz_deseni": OLUMSUZ, "senaryolar": senaryolar},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    for s in senaryolar:
        print(f"{s['id']} {s['ogrenci_id']} {s['beklenen_arac']:18} -> "
              + "; ".join(k["aciklama"] for k in s["cevap_kontrolleri"]))


if __name__ == "__main__":
    main()
