"""Bilgi getirme başarısının Recall@k ile ölçülmesi (TÜBİTAK formu, bölüm 2.2).

Recall@k: bir sorunun ilgili maddelerinden kaçının ilk k sonuçta bulunduğunun oranı,
tüm sorular üzerinden ortalaması. Ayrıca "isabet@k" (en az bir ilgili madde bulundu mu) raporlanır.
"""
import json
from pathlib import Path

from .indeks import ara

KOK = Path(__file__).resolve().parents[2]


def degerlendir(soru_dosyasi=KOK / "data/scenarios/rag_gelistirme.json", k=5) -> dict:
    sorular = json.loads(Path(soru_dosyasi).read_text(encoding="utf-8"))["sorular"]
    ayrintilar = []
    for s in sorular:
        sonuclar = ara(s["soru"], k)
        bulunan = [f"{r['belge']}:{r['madde']}" for r in sonuclar]
        ilgili = set(s["ilgili"])
        yakalanan = ilgili & set(bulunan)
        ayrintilar.append({
            "soru": s["soru"], "ilgili": sorted(ilgili), "getirilen": bulunan,
            "recall": len(yakalanan) / len(ilgili), "isabet": bool(yakalanan),
            "ilk_dogru_sira": next((i + 1 for i, b in enumerate(bulunan) if b in ilgili), None),
        })
    n = len(ayrintilar)
    return {
        "k": k,
        "soru_sayisi": n,
        f"recall@{k}": round(sum(a["recall"] for a in ayrintilar) / n, 3),
        f"isabet@{k}": round(sum(a["isabet"] for a in ayrintilar) / n, 3),
        "mrr": round(sum(1 / a["ilk_dogru_sira"] for a in ayrintilar if a["ilk_dogru_sira"]) / n, 3),
        "ayrintilar": ayrintilar,
    }
