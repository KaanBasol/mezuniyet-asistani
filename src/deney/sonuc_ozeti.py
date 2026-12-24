"""Mobil uygulamadaki "Araştırma sonuçları" sayfası için deney sonuçlarının özeti.

Sayılar doğrudan deney kayıtlarından hesaplanır; experiments/results/rapor.md ile aynıdır:
  * deney_sonuclari.jsonl          — 50 senaryo × 3 model × 3 tekrar (yönerge v2)
  * v1/deney_sonuclari.jsonl       — aynı deney, yönerge v1
  * uygulama_kontrolu.jsonl        — 4 hazır soru × 6 öğrenci × 3 model (yönerge v2)
  * uygulama_kontrolu_v3.jsonl     — aynı kontrol, uygulama yönergesi v3
  * rag_recall.json                — bilgi getirme ölçümü
"""
import json
import statistics
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
SONUC = KOK / "experiments/results"
MODELLER = {"lfm3:1.7b": "LFM3", "qwen2.5:1.5b": "Qwen2.5", "gemma3:1b": "Gemma 3"}
HATA_ADLARI = {
    "yanlis_arac": "Yanlış araç",
    "eksik_arac_cagirma": "Araç çağırmadı",
    "hatali_parametre": "Hatalı parametre",
    "yanlis_sonuc_yorumlama": "Sonucu yanlış yorumladı",
    "yanlis_kural": "İlgisiz madde gösterdi",
}
SORU_ADLARI = {"mezuniyet": "Mezun olabilir miyim?", "gano": "Genel not ortalamam kaç?",
               "basarisiz": "Hangi derslerden kaldım?", "kalan_akts": "Mezuniyete kaç AKTS kaldı?"}


def _oku(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()] if yol.exists() else []


def _yuzde(kayitlar: list[dict], alan) -> float | None:
    if not kayitlar:
        return None
    deger = alan if callable(alan) else (lambda k: bool(k.get(alan)))
    return round(100 * sum(1 for k in kayitlar if deger(k)) / len(kayitlar), 1)


def _modele_gore(kayitlar: list[dict]) -> dict[str, list[dict]]:
    return {m: [k for k in kayitlar if k["model"] == m] for m in MODELLER}


def _deney_ozeti(kayitlar: list[dict]) -> dict:
    gruplar = _modele_gore(kayitlar)
    genel = []
    for m, ad in MODELLER.items():
        d = gruplar[m]
        if not d:
            continue
        genel.append({
            "model": m, "ad": ad, "calistirma": len(d),
            "kural_dogrulugu": _yuzde(d, "kural_dogru"),
            "arac_basarisi": _yuzde(d, "arac_cagirma_basari"),
            "madde_gosterme": _yuzde(d, lambda k: k.get("madde_atfi") == "dogru"),
            "ortanca_sure_sn": round(statistics.median(k["sure_toplam_sn"] for k in d), 1),
            "bellek_gb": round(max((k.get("bellek_bayt") or 0) for k in d) / 2**30, 2),
        })
    kategoriler = []
    for kat in sorted({k["kategori"] for k in kayitlar}):
        kategoriler.append({"kategori": kat, "degerler": {
            m: _yuzde([k for k in gruplar[m] if k["kategori"] == kat], "kural_dogru") for m in MODELLER}})
    hatalar = []
    for kod, ad in HATA_ADLARI.items():
        sayilar = {m: sum(1 for k in gruplar[m] if k.get("hata_sinifi") == kod) for m in MODELLER}
        if any(sayilar.values()):
            hatalar.append({"hata": ad, "sayilar": sayilar})
    return {"genel": genel, "kategoriler": kategoriler, "hatalar": hatalar}


def _ornek_senaryolar(kayitlar: list[dict]) -> list[dict]:
    """Her kategoriden, modeller arasındaki farkı en iyi gösteren bir senaryo (3 tekrarın sonucu)."""
    senaryolar = {}
    for k in kayitlar:
        senaryolar.setdefault(k["senaryo_id"], []).append(k)
    secilen = {}
    for sid, ks in sorted(senaryolar.items()):
        dogru = {m: sum(1 for k in ks if k["model"] == m and k["kural_dogru"]) for m in MODELLER}
        fark = max(dogru.values()) - min(dogru.values())
        kat = ks[0]["kategori"]
        if kat not in secilen or fark > secilen[kat]["fark"]:
            secilen[kat] = {"fark": fark, "senaryo_id": sid, "kategori": kat, "soru": ks[0]["soru"],
                            "ogrenci_id": ks[0]["ogrenci_id"],
                            "sonuclar": {m: {"dogru": dogru[m], "toplam": sum(1 for k in ks if k["model"] == m),
                                             "arac": next((k["arac"] for k in ks if k["model"] == m), None)}
                                         for m in MODELLER}}
    return [{k: v for k, v in s.items() if k != "fark"} for s in secilen.values()]


def _uygulama_ozeti(kayitlar: list[dict]) -> dict | None:
    if not kayitlar:
        return None
    gruplar = _modele_gore(kayitlar)
    return {
        "toplam_soru": len(kayitlar) // len(MODELLER),
        "modeller": {m: {"dogru": sum(1 for k in gruplar[m] if k["otomatik_dogru"]), "toplam": len(gruplar[m])}
                     for m in MODELLER},
        "sorular": [{"soru": ad, "degerler": {
            m: sum(1 for k in gruplar[m] if k["soru_turu"] == tur and k["otomatik_dogru"]) for m in MODELLER},
            "toplam": len({k["ogrenci_id"] for k in kayitlar})} for tur, ad in SORU_ADLARI.items()],
    }


def ozet() -> dict:
    v2 = _oku(SONUC / "deney_sonuclari.jsonl")
    v1 = _oku(SONUC / "v1/deney_sonuclari.jsonl")
    recall = json.loads((SONUC / "rag_recall.json").read_text(encoding="utf-8")) \
        if (SONUC / "rag_recall.json").exists() else {}
    return {
        "modeller": MODELLER,
        "deney": {
            "aciklama": "50 senaryo × 3 model × 3 tekrar = 450 çalıştırma (yönerge v2)",
            "senaryo_sayisi": len({k["senaryo_id"] for k in v2}),
            "calistirma": len(v2),
            **_deney_ozeti(v2),
            "ornek_senaryolar": _ornek_senaryolar(v2),
        },
        "surumler": [{"model": m, "ad": ad,
                      "v1": _yuzde([k for k in v1 if k["model"] == m], "kural_dogru"),
                      "v2": _yuzde([k for k in v2 if k["model"] == m], "kural_dogru")} for m, ad in MODELLER.items()],
        "bilgi_getirme": {"recall_at_5": recall.get("recall@5"), "soru_sayisi": recall.get("soru_sayisi"),
                          "deney_recall_at_5": round(statistics.mean(k["recall@5"] for k in v2), 3) if v2 else None},
        "uygulama": {"v2": _uygulama_ozeti(_oku(SONUC / "uygulama_kontrolu.jsonl")),
                     "v3": _uygulama_ozeti(_oku(SONUC / "uygulama_kontrolu_v3.jsonl"))},
    }
