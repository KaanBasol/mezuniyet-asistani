"""BGE-M3 vektörleştirme ve ChromaDB tabanlı bilgi getirme.

BGE-M3 (BAAI/bge-m3) modelinin yoğun (dense) vektörleri Ollama üzerinden alınır
(Hugging Face indirmesi bu bilgisayarda çok yavaş olduğu için aynı model Ollama kütüphanesinden kullanılır).
Vektörleştirme işlemcide (num_gpu=0) çalışır; böylece 4 GB'lık ekran kartı belleği
yalnızca dil modeline kalır (TÜBİTAK formu, risk 2).
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import chromadb
import ollama

KOK = Path(__file__).resolve().parents[2]
CHROMA_KLASORU = KOK / "data/processed/chroma"
PARCA_DOSYASI = KOK / "data/processed/parcalar.jsonl"
KOLEKSIYON = "yonetmelik"
MODEL_ADI = "bge-m3"  # Ollama etiketi; kaynak model BAAI/bge-m3


def _normalize(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def vektorlestir(metinler: list[str], parti: int = 8) -> list[list[float]]:
    sonuc = []
    for i in range(0, len(metinler), parti):
        r = ollama.embed(model=MODEL_ADI, input=metinler[i:i + parti],
                         options={"num_gpu": 0}, keep_alive="10m")
        sonuc += [_normalize(v) for v in r.embeddings]
    return sonuc


def _istemci():
    return chromadb.PersistentClient(path=str(CHROMA_KLASORU))


def indeks_olustur(parcalar: list[dict]) -> int:
    istemci = _istemci()
    if KOLEKSIYON in [c.name for c in istemci.list_collections()]:
        istemci.delete_collection(KOLEKSIYON)
    kol = istemci.create_collection(KOLEKSIYON, metadata={"hnsw:space": "cosine"})
    kol.add(
        ids=[p["id"] for p in parcalar],
        documents=[p["metin"] for p in parcalar],
        embeddings=vektorlestir([p["metin"] for p in parcalar]),
        metadatas=[{k: p[k] for k in ("belge", "belge_adi", "madde", "baslik", "parca_no", "kaynak")}
                   for p in parcalar],
    )
    return kol.count()


@lru_cache(maxsize=1)
def _koleksiyon():
    return _istemci().get_collection(KOLEKSIYON)


def ara(soru: str, k: int = 5) -> list[dict]:
    """Soruya anlamca en yakın k yönetmelik parçasını döndürür."""
    sonuc = _koleksiyon().query(query_embeddings=vektorlestir([soru]), n_results=k)
    return [{"id": i, "metin": d, "benzerlik": round(1 - uz, 4), **m}
            for i, d, uz, m in zip(sonuc["ids"][0], sonuc["documents"][0],
                                   sonuc["distances"][0], sonuc["metadatas"][0])]


def parcalari_yukle() -> list[dict]:
    return [json.loads(s) for s in PARCA_DOSYASI.read_text(encoding="utf-8").splitlines()]
