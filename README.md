# Mezuniyet Planlama Asistanı — Bitirme Projesi

**Başlık:** Küçük Dil Modellerinin Türkçe Üniversite Yönetmeliklerini Uygulama ve Araç Çağırma
Başarımlarının Karşılaştırılması: Ajan Tabanlı Mezuniyet Planlama Asistanı Örneği

Kaan Başol — Karabük Üniversitesi Bilgisayar Mühendisliği (TÜBİTAK 2209-A)

**Birinci dönem ilerleme raporu:** [`ILK_DONEM_RAPORU.md`](ILK_DONEM_RAPORU.md)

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
| `mobil/` | Flutter mobil uygulama |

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
- [x] Adım 8 — FastAPI sunucusu (`api/main.py`)
- [x] Adım 9 — Flutter mobil uygulama: 8 ekran, telefondan tarayıcıyla erişim (`mobil/`, `CALISTIRMA.md`)
- [x] Adım 10 — İlk tam deney (450 çalıştırma) ve analiz raporu (cevap yönergesi v1)
- [x] Adım 11 — Türkçe cevap kalitesi: yönerge v2, Türkçe neden cümleleri, ikinci tam deney
- [x] Adım 12 — Forma uyum: transkriptlerde ders adı/AKTS/başarı durumu, "yanlış kural" hata sınıfı,
      bilgi getirme katkısı ve model nicemleme tabloları, açık erişimli veri kümesi (`data/README.md`)
- [x] Adım 13 — Uygulama kabul kontrolü: 4 hazır soru × 6 öğrenci × 3 model = 72 cevabın elle
      değerlendirilmesi (doğruluk, Türkçe, anlaşılırlık) ve bulunan uygulama hatalarının düzeltilmesi
      ([`experiments/results/uygulama_kontrolu.md`](experiments/results/uygulama_kontrolu.md))
- [x] Adım 13a — Uygulama yönergesi v3 (yalnızca uygulamada; deney v2 olarak kalır): 72 soruluk kontrolde
      LFM3 14→21, Qwen 10→20, Gemma 2→14 doğru (/24). Araştırma sonuçları ekranı, hazır örnek öğrenciler
- [ ] Adım 13b — Deney örnekleminin elle doğrulanması, bulguların tez/rapor metnine aktarılması (2. dönem)
- [ ] Adım 14 — Android APK, kullanıcı denemesi, makale/rapor yazımı (2. dönem)

Toplam 91 otomatik test: `.\.venv\Scripts\python.exe -m pytest`

## Mobil uygulama

Flutter ile yazıldı; modeller bilgisayardaki sunucuda çalışır, telefon aynı Wi-Fi'dan
`http://<bilgisayar IP>:8000` adresini açar (ayrıntı: [`CALISTIRMA.md`](CALISTIRMA.md)).

| Ekran | İşlev |
|---|---|
| Ana sayfa | Özet kutucukları, filtreler (mezun olabilir, kalan dersi var, GANO < 2, uzatma), sınıflara göre gruplanmış öğrenci kartları |
| Transkript yükle | JSON transkript yükleme ve doğrulama |
| Durum | Mezuniyet kararı ve nedenleri, AKTS halkası, GANO, dönem grafiği, tekrar alınacak dersler |
| Transkript | Yarıyıllara göre dersler: kod, ad, AKTS, harf notu, başarı durumu |
| Ders planı | Ders seçimi ve yönetmeliğe uygunluk kontrolü (AKTS sınırı, ön koşul) |
| Asistan | Her modelin ayrı sohbet sayfası, hazır sorular, araç ve biçim hatası uyarıları, "Nasıl cevapladı?" paneli (bulunan maddeler → modelin araç çağrısı → Python sonucu → cevap) |
| Araştırma sonuçları | Deneyin grafikleri: genel karşılaştırma, kategoriler, hata türleri, örnek senaryolar, uygulama testi (v2/v3) |
| Yeni öğrenci | Tek dokunuşla 5 hazır örnek öğrenci ya da JSON transkript yükleme |
| Karşılaştır | Aynı soru üç modele sırayla sorulur; Python'un doğru cevabı üstte, her model için "Araç" ve "Sonuç" doğru/yanlış işareti ve süre |

Uygulamada model, araç çağrısına başka bir öğrenci numarası yazsa da araç yalnızca seçili öğrenci için
çalışır (gizlilik önlemi); deneyde bu önlem kapalıdır, böylece modelin parametre hatası ölçülmeye devam eder.

## Güncel deney sonuçları (cevap yönergesi v2, 450 çalıştırma, 2026-12-12)

| Model | Kural uygulama doğruluğu | Araç çağırma başarısı | İlgili madde gösterme | Ortanca süre | Bellek |
|---|---|---|---|---|---|
| LFM3-1.7B | %62,7 | %54,7 | %53,3 | 3,2 sn | 1,2 GB |
| Qwen2.5-1.5B-Instruct | %49,3 | %42,0 | %4,0 | 3,0 sn | 1,3 GB |
| Gemma 3 1B IT | %31,3 | %18,7 | %7,3 | 3,9 sn | 0,9 GB |

- Yönerge v2 (karar ve cümle başlangıcı verilir, Türkçe neden cümleleri) kural doğruluğunu üç modelde de
  artırdı (+8 ile +13 puan); sonuç yorumlama hataları yaklaşık yarıya indi. Araç seçimi değişmedi, çünkü
  araç adımı yönergesi aynı kaldı. v2 yalnızca geliştirme öğrencisi S000 üzerinde ayarlandı.
- Gemma'nın baskın hatası yine **yanlış araç** (91/150); Qwen'de **eksik araç çağırma** (50/150).
- Yalnızca LFM3 cevaplarında düzenli olarak yönetmelik maddesi gösteriyor; 9 cevabında ilgisiz madde
  gösterildi ("yanlış kural" sınıfı).
- İlgili madde getirilemeyen senaryolarda doğruluk düşmedi. Bu senaryolar sayıca az (8/50)
  olduğundan fark güvenilir değildir; hesap araçla yapıldığı için madde metni cevabın doğruluğunu sınırlı
  etkiliyor olabilir. 2. dönemde ayrıntılı incelenecek.
- Tüm modeller 4-bit (Q4_K_M) GGUF. Ayrıntılar: [`experiments/results/rapor.md`](experiments/results/rapor.md)
- Uygulamadaki hazır sorularla yapılan elle kontrolde (72 cevap) doğru cevap sayısı: LFM3 14/24,
  Qwen 9/24, Gemma 2/24. En zor soru GANO; LFM3 dönem ortalamasını genel ortalama sanıyor.
  Ayrıntı: [`experiments/results/uygulama_kontrolu.md`](experiments/results/uygulama_kontrolu.md)

## İlk deney sonuçları (yönerge v1, 450 çalıştırma, 2026-12-10, `experiments/results/v1/`)

| Model | Kural uygulama doğruluğu | Araç çağırma başarısı | Ortanca yanıt süresi | Bellek |
|---|---|---|---|---|
| LFM3-1.7B | %51,3 | %54,7 | 4,3 sn | 1,2 GB |
| Qwen2.5-1.5B-Instruct | %36,7 | %39,3 | 2,6 sn | 1,3 GB |
| Gemma 3 1B IT | %23,3 | %18,7 | 2,5 sn | 0,9 GB |

- En sık hata: Gemma'da **yanlış araç** (91/150; ör. var olmayan `mezun_kontrol` aracını uydurma),
  Qwen'de **eksik araç çağırma** (53/150).
- En zor kategori GNO ve başarısız dersler (Gemma %0); en kolay mezuniyet koşulları (LFM3 %77).
- Elle incelenen örneklerde yorum hataları görüldü (ör. "GANO 2,56, 2,00'yi aşmıyor").
- 50 senaryoda bilgi getirme Recall@5 = 0,753 (geliştirme setinde 0,923).
- Ayrıntılar: [`experiments/results/rapor.md`](experiments/results/rapor.md)

> Puanlama otomatiktir (`src/deney/puanlama.py`). İlk denetimde bazı Türkçe olumsuz kalıplar
> ("mezun olmamaktan") kaçırılıyordu; kalıplar genişletildi ve tüm kayıtlar `scripts/yeniden_puanla.py`
> ile yeniden puanlandı. Raporlamadan önce rastgele bir örneklemin elle kontrol edilmesi önerilir.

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
