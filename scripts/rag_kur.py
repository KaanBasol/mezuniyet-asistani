"""Yönetmelikleri parçalar, BGE-M3 ile vektörleştirip ChromaDB'ye yazar ve Recall@5 ölçer.

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\rag_kur.py
Çıktılar: data/processed/parcalar.jsonl, data/processed/chroma/, experiments/results/rag_recall.json
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from src.rag.degerlendirme import degerlendir  # noqa: E402
from src.rag.indeks import indeks_olustur  # noqa: E402
from src.rag.parcalama import kaydet, parcalari_olustur  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parcalar = parcalari_olustur()
    kaydet(parcalar)
    print(f"{len(parcalar)} parça: {dict(Counter(p['belge'] for p in parcalar))}")

    t0 = time.perf_counter()
    print(f"ChromaDB'ye yazıldı: {indeks_olustur(parcalar)} parça ({time.perf_counter() - t0:.0f} sn)")

    sonuc = degerlendir()
    (KOK / "experiments/results/rag_recall.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRecall@5 = {sonuc['recall@5']}   İsabet@5 = {sonuc['isabet@5']}   MRR = {sonuc['mrr']}\n")
    for a in sonuc["ayrintilar"]:
        isaret = "✅" if a["recall"] == 1 else ("🟡" if a["isabet"] else "❌")
        print(f"{isaret} {a['soru'][:70]:70} ilgili={a['ilgili']} getirilen={a['getirilen'][:3]}")


if __name__ == "__main__":
    main()
