"""Bilgisayar Mühendisliği (%30 İngilizce) 2023 müfredatını data/processed/mufredat.json'a yazar.

Kaynak: data/raw/mufredat_bm_turkce_2023.pdf ve data/raw/mufredat_bm_turkce_ders_plani.pdf
(program kodu 0205 / 0206). Veriler PDF'ten elle aktarılmış ve aşağıda toplam kontrolleri yapılmıştır.

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\build_mufredat.py
"""
import json
from pathlib import Path

# (kod, ad, teorik, uygulama, ulusal_kredi, akts, dil)
ZORUNLU = {
    1: [("BSM101", "Programlama Dilleri I", 2, 2, 3, 6, "TR"),
        ("CPE103", "Introduction to Computer Engineering", 2, 0, 2, 6, "EN"),
        ("FIZ195", "Genel Fizik I", 3, 2, 4, 5, "TR"),
        ("FOL183", "Foreign Language I", 2, 0, 2, 2, "EN"),
        ("KIM195", "Genel Kimya", 3, 2, 4, 5, "TR"),
        ("MAT195", "Matematik I", 4, 0, 4, 4, "TR"),
        ("TUR181", "Türk Dili I", 2, 0, 2, 2, "TR")],
    2: [("BSM104", "Programlama Dilleri II", 2, 2, 3, 10, "TR"),
        ("CEC118", "Probability and Statistics", 3, 0, 3, 3, "EN"),
        ("FIZ196", "Genel Fizik II", 3, 2, 4, 5, "TR"),
        ("FOL184", "Foreign Language II", 2, 0, 2, 2, "EN"),
        ("MAT196", "Matematik II", 4, 0, 4, 4, "TR"),
        ("MAT198", "Lineer Cebir", 4, 0, 4, 4, "TR"),
        ("TUR182", "Türk Dili II", 2, 0, 2, 2, "TR")],
    3: [("AIT181", "Atatürk İlkeleri ve İnkılap Tarihi I", 2, 0, 2, 2, "TR"),
        ("BSM203", "Mantık Devreleri", 3, 1, 3, 5, "TR"),
        ("BSM205", "Devre Analizi", 3, 1, 3, 5, "TR"),
        ("CPE207", "Object-Oriented Programming", 2, 2, 3, 6, "EN"),
        ("CPE209", "Data Structures", 3, 1, 3, 6, "EN"),
        ("FOL281", "Technical Foreign Language I", 2, 0, 2, 2, "EN"),
        ("MAT289", "Diferansiyel Denklemler", 4, 0, 4, 4, "TR")],
    4: [("AIT182", "Atatürk İlkeleri ve İnkılap Tarihi II", 2, 0, 2, 2, "TR"),
        ("BSM204", "Ayrık Matematik", 3, 0, 3, 5, "TR"),
        ("BSM206", "Algoritmalar", 3, 1, 3, 6, "TR"),
        ("BSM208", "Elektronik Devreler", 3, 1, 3, 5, "TR"),
        ("CPE210", "Database Systems", 3, 1, 3, 5, "EN"),
        ("CPE212", "Internet Based Programming", 2, 1, 2, 5, "EN"),
        ("FOL282", "Technical Foreign Language II", 2, 0, 2, 2, "EN")],
    5: [("BSM323", "Mikroişlemciler", 3, 1, 3, 6, "TR"),
        ("BSM385", "Staj I", 0, 2, 1, 3, "TR"),
        ("CEC315", "Numerical Analysis", 3, 0, 3, 3, "EN"),
        ("CPE305", "Operating Systems", 3, 1, 3, 6, "EN"),
        ("OMD305", "İş Sağlığı ve Güvenliği I", 2, 0, 2, 2, "TR")],
    6: [("BSM302", "Otomata Teorisi", 3, 1, 3, 6, "TR"),
        ("BSM304", "Bilgisayar Mimarisi", 3, 1, 3, 5, "TR"),
        ("CPE306", "Computer Networks", 3, 1, 3, 5, "EN"),
        ("OMD306", "İş Sağlığı ve Güvenliği II", 2, 0, 2, 2, "TR"),
        ("OMD312", "Mühendislik Etiği", 2, 0, 2, 2, "TR")],
    7: [("BSM485", "Staj II", 0, 2, 1, 3, "TR"),
        ("BSM487", "Bitirme Projesi I", 0, 2, 1, 7, "TR")],
    8: [("BSM488", "Bitirme Projesi II", 0, 2, 1, 10, "TR")],
}

SECMELI_HAVUZ = {
    "teknik_a_guz": [  # 5. yarıyıl teknik seçmeli (A)
        ("CPE309", "Data Communication"), ("CPE311", "Computer Graphics"),
        ("CPE313", "Robot Technologies"), ("CPE315", "System Programming"),
        ("CPE317", "Visual Programming")],
    "teknik_a_bahar": [  # 6. yarıyıl teknik seçmeli (A)
        ("CPE308", "Signals and Systems"), ("CPE310", "Software Engineering"),
        ("CPE312", "Introduction to Machine Learning"), ("CPE314", "Remote Sensing Technologies"),
        ("CPE316", "Embedded Systems")],
    "sosyal_guz": [  # 5. yarıyıl sosyal seçmeli (B)
        ("MSD301", "İş Hukuku"), ("MSD303", "Patent ve Endüstriyel Tasarım"),
        ("MSD307", "İletişim Becerileri"), ("MSD309", "Uluslararası İletişim"),
        ("MSD311", "Kritik Analitik Düşünme Teknikleri"), ("MSD313", "Proje Yönetimi")],
    "sosyal_bahar": [  # 6. yarıyıl sosyal seçmeli (B)
        ("MSD302", "Araştırma ve Sunum Teknikleri"), ("MSD306", "Yönetim Sistemleri"),
        ("MSD310", "Kurumsal Davranış"), ("MSD312", "Standardizasyon"),
        ("MSD314", "İletişim Sanatı"), ("MSD316", "Sürdürülebilirlik ve Enerji Yönetimi")],
    "teknik_b": [  # 7. veya 8. yarıyıl teknik seçmeli (B)
        ("BSM404", "Paralel Programlama"), ("BSM405", "Web Servisleri"),
        ("BSM406", "Oyun Programlama"), ("BSM407", "GPS Tabanlı Sistemler"),
        ("BSM408", "Sayısal İşaret İşleme"), ("BSM409", "Görüntü İşleme"),
        ("BSM410", "Sunucu Taraflı Programlama"), ("BSM411", "Yapay Zeka"),
        ("BSM412", "Örüntü Tanıma"), ("BSM413", "Kablosuz Ağlar"),
        ("BSM414", "Mobil Programlama"), ("BSM415", "Derleyici Tasarımı"),
        ("BSM416", "Biyoenformatik"), ("BSM417", "Veri Madenciliği"),
        ("BSM418", "Optimizasyon Teorisi"), ("BSM419", "Coğrafi Bilgi Sistemleri"),
        ("BSM420", "Bilgisayar ve Ağ Güvenliği"), ("BSM421", "Bulut Bilişim"),
        ("BSM422", "Bilgisayarla Görme ve Görüntüleme Teknikleri"),
        ("BSM450", "Biyomedikal Sistemler"), ("BSM451", "Radar Sistemleri Temelleri"),
        ("BSM452", "Endüstriyel Otomasyon Sistemleri I"),
        ("BSM453", "Blokzincir Teknolojisi Temelleri")],
}
# (teorik, uygulama, ulusal_kredi, akts, dil, dönem) — havuzdaki tüm dersler için ortak
HAVUZ_OZELLIK = {
    "teknik_a_guz": (3, 1, 3, 4, "EN", 5), "teknik_a_bahar": (3, 1, 3, 4, "EN", 6),
    "sosyal_guz": (2, 0, 2, 2, "TR", 5), "sosyal_bahar": (2, 0, 2, 2, "TR", 6),
    "teknik_b": (3, 0, 3, 5, "TR", None),  # 7. veya 8. yarıyıl
}

ON_KOSULLAR = {  # ders: [başarılmış olması gereken dersler]
    "MAT289": ["MAT195"],
    "BSM208": ["BSM205"],
    "CPE209": ["BSM104"],
    "CEC315": ["MAT198"],
    "BSM304": ["BSM203"],
}
# Bitirme Projesi I/II: 1. ve 2. sınıf derslerinin tamamından başarılı olmak gerekir.
BITIRME_ON_KOSUL = [k[0] for d in (1, 2, 3, 4) for k in ZORUNLU[d]]


def ders(kod, ad, t, u, kr, akts, dil, donem, tur, grup=None):
    return {"kod": kod, "ad": ad, "teorik": t, "uygulama": u, "ulusal_kredi": kr,
            "akts": akts, "dil": dil, "yariyil": donem, "tur": tur, "secmeli_grup": grup,
            "on_kosul": ON_KOSULLAR.get(kod, BITIRME_ON_KOSUL if kod in ("BSM487", "BSM488") else [])}


def main():
    dersler = []
    for donem, liste in ZORUNLU.items():
        dersler += [ders(*d, donem, "zorunlu") for d in liste]
    for grup, liste in SECMELI_HAVUZ.items():
        t, u, kr, akts, dil, donem = HAVUZ_OZELLIK[grup]
        dersler += [ders(kod, ad, t, u, kr, akts, dil, donem, "secmeli", grup) for kod, ad in liste]
    dersler.append(ders("BSM400", "İşletmede Mesleki Eğitim", 5, 15, 12, 20, "TR", None,
                        "secmeli", "isletme"))

    mufredat = {
        "program": "Bilgisayar Mühendisliği (%30 İngilizce)",
        "program_kodu": "0205 / 0206",
        "mufredat_yili": 2023,
        "kaynak": ["data/raw/mufredat_bm_turkce_2023.pdf", "data/raw/mufredat_bm_turkce_ders_plani.pdf"],
        "mezuniyet": {
            "toplam_akts": 240,
            "min_gno": 2.00,
            "kaynak_madde": "Ölçme ve Değerlendirme Esasları Yönergesi Madde 11",
            "secmeli_gereksinim": [
                {"grup": "teknik_a_guz", "ders_sayisi": 2, "akts": 8, "yariyil": 5},
                {"grup": "sosyal_guz", "ders_sayisi": 1, "akts": 2, "yariyil": 5},
                {"grup": "teknik_a_bahar", "ders_sayisi": 2, "akts": 8, "yariyil": 6},
                {"grup": "sosyal_bahar", "ders_sayisi": 1, "akts": 2, "yariyil": 6},
            ],
            "dorduncu_sinif_secenekleri": {
                "aciklama": "4. sınıfta ya İşletmede Mesleki Eğitim (BSM400, 20 AKTS) + 4 teknik seçmeli (B), "
                            "ya da İşletmede Mesleki Eğitim almadan 8 teknik seçmeli (B) alınır. "
                            "Bir ders hem 7. hem 8. yarıyılda alınamaz.",
                "isletme_ile": {"BSM400": 1, "teknik_b": 4},
                "isletmesiz": {"teknik_b": 8},
            },
        },
        "notlar": [
            "Üniversite Seçmeli Dersleri (ÜSD) kredisiz sertifika dersleridir; transkriptte yer almaz, "
            "GNO'ya katılmaz ve 240 AKTS'ye dahil değildir (Seçmeli Dersler Yönergesi Madde 7/5-6).",
            "Hazırlık sınıfı (BSM000/BSM00B) 0 AKTS'dir ve kapsam dışıdır.",
        ],
        "dersler": dersler,
    }

    # --- Tutarlılık kontrolleri ---
    zorunlu_akts = sum(d["akts"] for d in dersler if d["tur"] == "zorunlu")
    secmeli_akts = sum(g["akts"] for g in mufredat["mezuniyet"]["secmeli_gereksinim"]) + 8 * 5
    assert zorunlu_akts + secmeli_akts == 240, (zorunlu_akts, secmeli_akts)
    for donem in (1, 2, 3, 4):
        assert sum(d[5] for d in ZORUNLU[donem]) == 30, donem
    kodlar = [d["kod"] for d in dersler]
    assert len(kodlar) == len(set(kodlar)), "tekrarlanan ders kodu"
    for kod, onk in ON_KOSULLAR.items():
        assert kod in kodlar and all(o in kodlar for o in onk), kod

    cikti = Path(__file__).resolve().parent.parent / "data" / "processed" / "mufredat.json"
    cikti.write_text(json.dumps(mufredat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Yazıldı: {cikti}")
    print(f"  {len(dersler)} ders | zorunlu {zorunlu_akts} AKTS + seçmeli {secmeli_akts} AKTS = 240")


if __name__ == "__main__":
    main()
