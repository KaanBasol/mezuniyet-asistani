# Mezuniyet Planlama Asistanı — Bitirme Projesi

**Küçük Dil Modellerinin Türkçe Üniversite Yönetmeliklerini Uygulama ve Araç Çağırma Başarımlarının
Karşılaştırılması: Ajan Tabanlı Mezuniyet Planlama Asistanı Örneği**

Kaan Başol — Karabük Üniversitesi Bilgisayar Mühendisliği · TÜBİTAK 2209-A önerisi

Öğrencinin mezuniyet, GANO, AKTS ve ön koşul sorularını KBÜ yönetmeliğine dayanarak cevaplayan bir asistan
ve bu asistan üzerinde üç küçük dil modelinin (LFM3-1.7B, Qwen2.5-1.5B, Gemma 3 1B) karşılaştırması.
Modeller bilgisayarda, internetsiz çalışır; sonuçlar telefondan açılan bir Flutter uygulamasında gösterilir.

**Birinci dönem durumu (Aralık 2026):** TÜBİTAK çalışma takvimindeki iş paketlerinin ağırlıklarına göre
yaklaşık **%96** tamamlandı. Sistem çalışıyor, 450 çalıştırmalık deney iki yönerge sürümüyle yapıldı,
8 ekranlı mobil uygulama telefonda çalışıyor, 91 otomatik test geçiyor.

## Sistem nasıl çalışır?

```
Öğrenci sorusu
  → [Bilgi getirme] Yönetmelikten ilgili 5 madde bulunur (BGE-M3 + ChromaDB)
  → [Küçük dil modeli] Uygun hesaplama aracını seçer, parametreleri JSON olarak yazar
  → [Python araçları] AKTS / GANO / ön koşul / mezuniyet kesin olarak hesaplanır
  → [Küçük dil modeli] Sonucu ilgili yönetmelik maddesine dayanarak Türkçe açıklar
```

Hesabı dil modeli değil, yönetmelik kurallarını uygulayan Python kodu yapar. Modeller yalnızca doğru aracı
seçme ve sonucu açıklama becerileriyle ölçülür.

## Sonuçlar

### Deney: 50 senaryo × 3 model × 3 tekrar = 450 çalıştırma (yönerge v2)

| Model | Kural uygulama doğruluğu | Araç çağırma başarısı | İlgili madde gösterme | Ortanca süre | Bellek |
|---|---|---|---|---|---|
| LFM3-1.7B | **%62,7** | **%54,7** | **%53,3** | 3,2 sn | 1,2 GB |
| Qwen2.5-1.5B-Instruct | %49,3 | %42,0 | %4,0 | 3,0 sn | 1,3 GB |
| Gemma 3 1B IT | %31,3 | %18,7 | %7,3 | 3,9 sn | 0,9 GB |

- **En başarılı model LFM3**; cevaplarında düzenli olarak yönetmelik maddesi gösteren tek model.
- **Yönerge önemli:** v1'den v2'ye geçiş kural doğruluğunu üç modelde de 8–13 puan artırdı
  (v1: %51,3 / %36,7 / %23,3; arşiv `experiments/results/v1/`).
- **Gemma'nın baskın hatası yanlış araç** (150'de 91; var olmayan araç adı uyduruyor), **Qwen'inki araç
  çağırmamak** (150'de 50; hesabı kendisi yapmaya çalışıyor).
- En zor kategori GANO ve başarısız dersler, en kolay kategori mezuniyet koşulları.
- Bilgi getirme Recall@5: geliştirme setinde 0,923, 50 deney senaryosunda 0,753.

Tablolar ve grafikler: [`experiments/results/rapor.md`](experiments/results/rapor.md)

### Uygulama testi: 4 hazır soru × 6 öğrenci × 3 model = 72 cevap

| Model | Yönerge v2 | Yönerge v3 (uygulama) |
|---|---|---|
| LFM3-1.7B | 14/24 | **21/24** |
| Qwen2.5-1.5B | 10/24 | **20/24** |
| Gemma 3 1B | 2/24 | **14/24** |

Uygulamada görülen hatalara göre yalnızca uygulamada kullanılan bir yönerge (v3) yazıldı. Deney kodu v2'de
bırakıldı, böylece deney sonuçları tekrarlanabilir kaldı. Ayrıntılar ve elle değerlendirme:
[`experiments/results/uygulama_kontrolu.md`](experiments/results/uygulama_kontrolu.md)

## Mobil uygulama

Flutter ile yazıldı. Modeller bilgisayardaki sunucuda çalışır; uygulamanın web sürümünü de aynı sunucu verir.
Telefon aynı ağdan `http://<bilgisayar IP>:8000` adresini açar.

| Ekran | İşlev |
|---|---|
| Ana sayfa | Özet kutucukları, filtreler, sınıflara göre gruplanmış sentetik öğrenci kartları |
| Araştırma sonuçları | Deneyin grafikleri: genel karşılaştırma, kategoriler, hata türleri, örnek senaryolar, uygulama testi |
| Yeni öğrenci | Tek dokunuşla 5 hazır örnek öğrenci ya da JSON transkript yükleme |
| Durum | Mezuniyet kararı ve nedenleri, AKTS halkası, GANO, dönem ortalamaları grafiği |
| Transkript | Yarıyıllara göre dersler: kod, ad, AKTS, harf notu, başarı durumu |
| Ders planı | Mezuniyet eksiklerine göre ders önerisi; planın AKTS, ön koşul ve dönem kontrolü |
| Asistan | Her modelle ayrı sohbet; "Nasıl cevapladı?" paneli (bulunan maddeler → araç çağrısı → Python sonucu → cevap) |
| Karşılaştır | Aynı soru üç modele; Python'un doğru cevabı üstte, her model için araç ve sonuç doğruluğu ile süre |

**Gizlilik:** Veriler tamamen sentetiktir (KVKK). Uygulamada model başka bir öğrenci numarası yazsa bile araç
yalnızca seçili öğrenci için çalışır; deneyde bu önlem kapalıdır, böylece parametre hataları ölçülür.

## Kurulum

Gerekenler: Python 3.12, [Ollama](https://ollama.com), Flutter (yalnızca uygulamayı yeniden derlemek için).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull lfm3:1.7b
ollama pull qwen2.5:1.5b
ollama pull gemma3:1b
ollama pull bge-m3
.\.venv\Scripts\python.exe scripts\rag_kur.py          # yönetmelik indeksi + Recall@5
```

## Çalıştırma

**Uygulama (bilgisayar ve telefon):**

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

- Sunucu açılırken üç model arka planda belleğe yüklenir (yaklaşık 30 sn); modeller 30 dakika bellekte kalır.
- Bilgisayarda: `http://localhost:8000` · Telefonda (aynı ağ): `http://<bilgisayar IP>:8000`, Chrome önerilir.
- Okul ağları cihazların birbirini görmesini engelleyebilir; o durumda telefonun kişisel erişim noktası kullanılır.
- Kapatmak için terminalde **Ctrl + C**.
- Yalnızca ekranları denemek için modeller yüklenmeden: `$env:MODEL_ISITMA="0"` ile başlatılır.

**Uygulamayı yeniden derleme** (`mobil/` klasöründe):

```powershell
flutter build web --base-href /app/
```

**Deney ve analiz:**

```powershell
.\.venv\Scripts\python.exe scripts\deney.py                # 450 çalıştırma (kaldığı yerden devam eder, ısınınca mola verir)
.\.venv\Scripts\python.exe scripts\analiz.py               # rapor.md, tablolar ve grafikler
.\.venv\Scripts\python.exe scripts\uygulama_kontrolu.py v3 # hazır soruların testi (v2 ya da v3)
.\.venv\Scripts\python.exe -m pytest                       # 91 otomatik test
```

## Klasör yapısı

| Klasör | İçerik |
|---|---|
| `data/raw/` | Yönetmelik, yönergeler ve müfredat PDF'leri |
| `data/processed/` | Metne dönüştürülmüş belgeler, `mufredat.json` (87 ders), ChromaDB indeksi |
| `data/transcripts/` | 30 sentetik öğrenci transkripti (5 profil) |
| `data/scenarios/` | 5 kategoride 50 test senaryosu |
| `src/tools/` | Python hesaplama araçları (AKTS, GANO, ön koşul, mezuniyet, ders yükü, başarısız dersler) |
| `src/rag/` | PDF işleme, madde parçalama, vektörleştirme, arama |
| `src/agent/` | Ajan: araç seçimi, ayrıştırma, cevap üretimi (yönerge v2 ve v3) |
| `src/deney/` | Puanlama, cevap kontrolü, sonuç özeti |
| `src/veri/` | Sentetik transkript ve örnek öğrenci üretimi |
| `scripts/` | Deney, analiz, uygulama kontrolü ve veri hazırlama betikleri |
| `experiments/results/` | Deney kayıtları, `rapor.md`, grafikler, uygulama kontrolü |
| `api/` | FastAPI sunucusu (uygulama buraya bağlanır, web sürümünü de sunar) |
| `mobil/` | Flutter uygulaması (`lib/ekranlar/` her ekran ayrı dosya) |
| `tests/` | Otomatik testler |

## Yöntemle ilgili notlar

- **Ortak araç çağırma biçimi:** Gemma 3 1B, Ollama'da yerleşik araç çağırmayı desteklemediği için üç modele de
  aynı JSON biçimi verilir ve Python tarafında ayrıştırılıp doğrulanır (formdaki risk 4'ün B planı).
- **Eşit koşullar:** Sıcaklık 0, sabit tohum, 8192 bağlam; LFM3'ün düşünme modu kapalı. Tüm modeller 4-bit (Q4_K_M).
- **Yönerge sürümleri:** v1 ve v2 deneyde, v3 yalnızca uygulamada kullanılır (`src/agent/ajan.py`, `yonerge`).
- **Puanlama otomatiktir** (`src/deney/puanlama.py`); uygulama testi ayrıca elle değerlendirilmiştir.
- **Ölçme yönergesi** taranmış PDF olduğu için elle metne aktarılmıştır (risk 1'in B planı).
- **GANO ağırlığı:** AKTS kullanılmıştır (Yönetmelik Madde 26).
- **Veri kümesi:** sentetik transkriptler ve senaryolar açık erişimlidir, CC BY 4.0 ([`data/README.md`](data/README.md)).

## İkinci dönem planı

- [ ] Yönerge v3 ile 450 çalıştırmalık deneyin tekrarlanması ve v2 ile karşılaştırılması
- [ ] Deney cevaplarından bir örneklemin elle doğrulanması; Türkçe cevap kalitesi için bir ölçüt
- [ ] Telefona kurulabilir Android sürümü (APK) ve küçük bir kullanıcı denemesi
- [ ] Bulguların bitirme raporu ve makale metnine aktarılması
