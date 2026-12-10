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
- [x] Adım 5 — RAG: 111 madde parçası, BGE-M3 (Ollama, CPU) + ChromaDB; geliştirme setinde
      **Recall@5 = 0.923** (`scripts/rag_kur.py`)
- [x] Adım 6 — Ortak JSON araç çağırma biçimli ajan (`src/agent/ajan.py`, `scripts/demo.py`)
- [x] Adım 7 — 50 senaryo (`scripts/uret_senaryolar.py`), puanlama (`src/deney/puanlama.py`),
      deney (`scripts/deney.py`), analiz (`scripts/analiz.py` → `experiments/results/rapor.md`)
- [x] Adım 8 — FastAPI sunucusu (`api/main.py`); toplam 73 test
- [~] Adım 9 — Flutter mobil prototip kaynak kodu (`mobil/`; Flutter SDK kurulunca derlenecek)
- [ ] Adım 10 — Bulguların raporlanması

## Deneyi çalıştırma

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull bge-m3   # bir kez
.\.venv\Scripts\python.exe scripts\rag_kur.py      # indeks + Recall@5
.\.venv\Scripts\python.exe scripts\deney.py        # 450 çalıştırma (kaldığı yerden devam eder)
.\.venv\Scripts\python.exe scripts\analiz.py       # tablolar ve grafikler
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### Yöntemle ilgili notlar
- **Ortak araç çağırma biçimi:** Gemma 3 1B, Ollama'da yerleşik araç çağırmayı desteklemediği için üç modele de
  aynı JSON biçimi sistem yönergesiyle verilir ve Python tarafında ayrıştırılıp doğrulanır (formdaki risk 4 B planı).
- **Düşünme modu:** LFM3 "düşünme" destekler, diğerleri desteklemez; eşit koşul için kapatılmıştır.
- **Ölçme yönergesi** taranmış PDF olduğu için elle metne aktarılmıştır (`data/processed/olcme_degerlendirme_yonergesi.txt`, risk 1 B planı).
- **GANO ağırlığı:** AKTS kullanılmıştır (Yönetmelik Madde 26); danışmanla teyit edilmelidir.
