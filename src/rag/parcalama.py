"""Yönetmelik ve yönerge belgelerini madde bazlı parçalara ayırır.

Yöntem (TÜBİTAK formu, bölüm 2.2):
  1. PDF'ler PyMuPDF ile metne çevrilir; sayfa numaraları ve gereksiz sayfalar atılır.
  2. Metin önce MADDE sınırlarına göre bölünür; madde başlığı (ör. "Mezuniyet") maddeye eklenir.
  3. ~500 belirteçten uzun maddeler 75 belirteç örtüşmeli pencerelere bölünür.
  4. Her parçanın başına "[Belge] Madde N - Başlık" bağlamı eklenir; belge, madde ve kaynak
     üst veri olarak saklanır.
"""
import json
import re
from pathlib import Path

import pymupdf

KOK = Path(__file__).resolve().parents[2]
MAKS_BELIRTEC = 500
ORTUSME = 75

# (belge_id, okunur ad, dosya, alınacak sayfalar (1'den başlar, None = hepsi), kesilecek son ek)
BELGELER = [
    ("yonetmelik", "Ön Lisans, Lisans Eğitim-Öğretim ve Sınav Yönetmeliği",
     "data/raw/egitim_ogretim_sinav_yonetmeligi.pdf", None, "Yönetmeliğin Yayımlandığı Resmî Gazete"),
    ("olcme", "Ölçme ve Değerlendirme Esasları Yönergesi",
     "data/processed/olcme_degerlendirme_yonergesi.txt", None, None),
    ("mezuniyet", "Mezuniyet ve Diploma Yönergesi",
     "data/raw/mezuniyet_diploma_yonergesi.pdf", range(2, 9), None),  # 1: Senato kararı, 9: dilekçe formu
    ("secmeli", "Üniversite Seçmeli Dersler Yönergesi",
     "data/raw/secmeli_dersler_yonergesi.pdf", None, "Toplantı Karar Sayısı"),
    ("yaz_okulu", "Yaz Okulu Yönergesi",
     "data/raw/yaz_okulu_yonergesi.pdf", None, None),
]

# "MADDE 5 –", "Madde 5-" ve tiresiz "Madde 16 (1)" biçimlerini yakalar
MADDE_DESENI = re.compile(r"^\s*((?:GEÇİCİ\s+)?MADDE\s+(\d+))\s*(?:[-–]|(?=\(\d))", re.IGNORECASE | re.MULTILINE)


def belge_metni(yol: str, sayfalar=None) -> str:
    dosya = KOK / yol
    if dosya.suffix == ".txt":
        return "\n".join(s for s in dosya.read_text(encoding="utf-8").splitlines() if not s.startswith("#"))
    doc = pymupdf.open(dosya)
    secili = sayfalar or range(1, doc.page_count + 1)
    return "\n".join(doc[i - 1].get_text() for i in secili)


def temizle(metin: str) -> str:
    satirlar = []
    for s in metin.splitlines():
        s = re.sub(r"\s+", " ", s).strip()
        if not s or re.fullmatch(r"\d{1,3}", s):  # boş satır / sayfa numarası
            continue
        satirlar.append(s)
    return "\n".join(satirlar)


def _baslik_mi(satir: str) -> bool:
    """Madde başlığı: kısa, nokta ile bitmeyen, fıkra/bent olmayan satır."""
    return (len(satir) < 100 and not satir.endswith((".", ",", ";", ":"))
            and not re.match(r"^(\(\d+\)|[a-zçğıöşü]\)|\d+\))", satir))


def maddelere_bol(metin: str) -> list[dict]:
    """Metni maddelere böler. Her maddenin başlığı, bir önceki satır(lar)dan alınır."""
    satirlar = metin.splitlines()
    baslangiclar = [i for i, s in enumerate(satirlar) if MADDE_DESENI.match(s)]
    maddeler = []
    for n, i in enumerate(baslangiclar):
        bitis = baslangiclar[n + 1] if n + 1 < len(baslangiclar) else len(satirlar)
        # bir sonraki maddenin başlığını ve BÖLÜM başlıklarını bu maddeden çıkar
        govde = satirlar[i:bitis]
        if bitis < len(satirlar):  # son madde değilse: [BÖLÜM, bölüm adı,] madde başlığı
            if len(govde) > 1 and _baslik_mi(govde[-1]):
                govde.pop()
            if len(govde) > 2 and "BÖLÜM" in govde[-2]:
                del govde[-2:]
            elif len(govde) > 1 and "BÖLÜM" in govde[-1]:
                govde.pop()
        baslik = satirlar[i - 1] if i > 0 and _baslik_mi(satirlar[i - 1]) else ""
        m = MADDE_DESENI.match(satirlar[i])
        maddeler.append({
            "madde": ("Geçici " if "GEÇİCİ" in m.group(1).upper() else "") + m.group(2),
            "baslik": baslik,
            "metin": " ".join(govde),
        })
    return maddeler


def _tokenizer():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained("BAAI/bge-m3")


def pencerele(metin: str, tok, maks=MAKS_BELIRTEC, ortusme=ORTUSME) -> list[str]:
    """Uzun metni belirteç sayısına göre örtüşmeli pencerelere böler (kelime sınırında)."""
    kodlama = tok(metin, add_special_tokens=False, return_offsets_mapping=True)
    ofsetler = kodlama["offset_mapping"]
    if len(ofsetler) <= maks:
        return [metin]
    parcalar, bas = [], 0
    while bas < len(ofsetler):
        son = min(bas + maks, len(ofsetler))
        bas_kr = ofsetler[bas][0]
        son_kr = ofsetler[son - 1][1]
        if son < len(ofsetler):  # kelimenin ortasında kesme
            bosluk = metin.rfind(" ", bas_kr, son_kr)
            son_kr = bosluk if bosluk > bas_kr else son_kr
        parcalar.append(metin[bas_kr:son_kr].strip())
        if son == len(ofsetler):
            break
        bas = son - ortusme
    return parcalar


def parcalari_olustur() -> list[dict]:
    tok = _tokenizer()
    parcalar = []
    for belge_id, ad, yol, sayfalar, kesme in BELGELER:
        metin = belge_metni(yol, sayfalar)
        if kesme and kesme in metin:
            metin = metin[:metin.index(kesme)]
        for m in maddelere_bol(temizle(metin)):
            baslik = f" - {m['baslik']}" if m["baslik"] else ""
            for j, govde in enumerate(pencerele(m["metin"], tok)):
                parcalar.append({
                    "id": f"{belge_id}-m{m['madde'].replace(' ', '')}-p{j}",
                    "belge": belge_id,
                    "belge_adi": ad,
                    "madde": m["madde"],
                    "baslik": m["baslik"],
                    "parca_no": j,
                    "kaynak": yol,
                    "metin": f"[{ad}] Madde {m['madde']}{baslik}\n{govde}",
                })
    return parcalar


def kaydet(parcalar: list[dict], yol=KOK / "data/processed/parcalar.jsonl"):
    with open(yol, "w", encoding="utf-8") as f:
        for p in parcalar:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
