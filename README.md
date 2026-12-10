# Mezuniyet Planlama Asistanı — Bitirme Projesi

**Başlık:** Küçük Dil Modellerinin Türkçe Üniversite Yönetmeliklerini Uygulama ve Araç Çağırma
Başarımlarının Karşılaştırılması: Ajan Tabanlı Mezuniyet Planlama Asistanı Örneği

Kaan Başol — Karabük Üniversitesi Bilgisayar Mühendisliği (TÜBİTAK 2209-A)

## Sistem nasıl çalışır?

```
Öğrenci sorusu
  → [RAG] Yönetmelikten ilgili maddeler bulunur (BGE-M3 + ChromaDB)
  → [Küçük dil modeli] Uygun hesaplama aracını seçer, parametreleri yazar
  → [Python araçları] AKTS / GNO / ön koşul / mezuniyet hesabı yapılır
  → [Küçük dil modeli] Sonucu yönetmelik maddesine dayanarak açıklar
```

Karşılaştırılan modeller: LFM3-1.7B, Qwen2.5-1.5B-Instruct, Gemma 3 1B IT
Deney: 50 senaryo × 3 model × 3 tekrar = 450 çalıştırma

## Klasör yapısı

| Klasör | İçerik |
|---|---|
| `data/raw/` | Yönetmelik ve müfredat PDF'leri (orijinal belgeler) |
| `data/processed/` | Temizlenmiş metin, `mufredat.json`, ChromaDB veritabanı |
| `data/transcripts/` | 30 sentetik öğrenci transkripti |
| `data/scenarios/` | 50 test senaryosu |
| `src/tools/` | Python hesaplama araçları (AKTS, GNO, ön koşul, mezuniyet) |
| `src/rag/` | PDF işleme, parçalama, vektörleştirme, arama |
| `src/agent/` | Dil modeli + araç çağırma döngüsü |
| `experiments/` | Deney scriptleri ve sonuç CSV'leri |
| `tests/` | Birim testleri |
| `api/` | FastAPI sunucusu (Flutter uygulaması buraya bağlanır) |

## Kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Modeller [Ollama](https://ollama.com) ile yerelde çalıştırılır.

## İlerleme

- [x] Adım 0 — Proje kurulumu
- [x] Adım 1 — Yönetmelik ve müfredat belgelerinin toplanması
- [x] Adım 2 — Müfredatın `mufredat.json` olarak yapılandırılması (`scripts/build_mufredat.py`)
- [x] Adım 3 — Hesaplama araçları ve birim testleri (6 araç, 34 test: `python -m pytest`)
- [x] Adım 4 — Sentetik transkript üretici (30 öğrenci, 5 profil: `scripts/uret_transkriptler.py`)
- [ ] Adım 5 — RAG (bilgi getirme) sistemi
- [ ] Adım 6 — İlk uçtan uca ajan demosu
- [ ] Adım 7 — Test senaryoları ve deney düzeneği
