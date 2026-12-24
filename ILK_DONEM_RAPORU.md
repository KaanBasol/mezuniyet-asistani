# Birinci Dönem İlerleme Raporu

**Proje:** Küçük Dil Modellerinin Türkçe Üniversite Yönetmeliklerini Uygulama ve Araç Çağırma
Başarımlarının Karşılaştırılması: Ajan Tabanlı Mezuniyet Planlama Asistanı Örneği
**Öğrenci:** Kaan Başol, Karabük Üniversitesi Bilgisayar Mühendisliği (TÜBİTAK 2209-A önerisi)
**Kaynak kod:** https://github.com/KaanBasol/mezuniyet-asistani
**Tarih:** 24 Aralık 2026

## 1. Özet

Birinci dönemde öneri formundaki sistemin tamamı çalışır hâle getirildi. Sistemin iki parçası var:

- **Mezuniyet planlama asistanı:** Öğrencinin sorusunu KBÜ yönetmeliğine dayanarak cevaplıyor. Hesapları Python araçlarıyla yapıyor, dil modeline yaptırmıyor.
- **Mobil uygulama:** Telefondan kullanılan bir Flutter uygulaması, 8 ekran.

Formdaki üç küçük dil modeli (LFM3-1.7B, Qwen2.5-1.5B, Gemma 3 1B) 50 senaryoluk bir deneyle karşılaştırıldı. Deney iki yönerge sürümüyle yapıldı, her biri 450 çalıştırma. Ayrıca mobil uygulamanın hazır soruları 72 cevapla test edildi. Uygulama için iyileştirilmiş yönerge (v3) ile doğru cevap sayısı model başına 24 soruda şöyle arttı: LFM3 14'ten 21'e, Qwen 10'dan 20'ye, Gemma 2'den 14'e.

TÜBİTAK takvimindeki iş paketlerinin ağırlıklarına göre ilerleme yaklaşık **%96**; proje takvimin ilerisinde.

## 2. TÜBİTAK çalışma takvimine göre durum

| İş paketi | Takvim | Ağırlık | Durum |
|---|---|---|---|
| İP1 Yönetmelik/müfredat incelemesi, 30 transkript, 50 senaryo | Ay 1–2 | %15 | Tamamlandı |
| İP2 Metne dönüştürme, BGE-M3 ile bilgi getirme, Recall@5 | Ay 3–4 | %20 | Tamamlandı |
| İP3 Ajan, Python hesaplama araçları, araç çağırma | Ay 5–6 | %20 | Tamamlandı |
| İP4 Üç modelin bütünleştirilmesi, ortak deney ortamı | Ay 7–8 | %15 | Tamamlandı |
| İP5 450 çalıştırmalık karşılaştırmalı deney | Ay 9–10 | %20 | Tamamlandı (iki kez) |
| İP6 Hata analizi ve prototip testleri | Ay 11–12 | %10 | Yaklaşık %60 |

## 3. Tamamlanan çalışmalar

| # | Çalışma | Çıktı |
|---|---|---|
| 1 | KBÜ Önlisans-Lisans Yönetmeliği, yönergeler ve Bilgisayar Mühendisliği müfredatı toplandı | `data/raw/` |
| 2 | Müfredat yapılandırıldı: 87 ders, AKTS, yarıyıl, ön koşul, seçmeli grupları | `data/processed/mufredat.json` |
| 3 | Yönetmelik kurallarını uygulayan 6 Python aracı: AKTS, GANO, ön koşul, mezuniyet, ders yükü, başarısız dersler | `src/tools/` |
| 4 | 30 sentetik öğrenci transkripti, 5 farklı profil. Gerçek öğrenci verisi kullanılmadı (KVKK). | `data/transcripts/` |
| 5 | Bilgi getirme (RAG): 111 madde parçası, BGE-M3 + ChromaDB. Geliştirme setinde Recall@5 = 0,923. | `src/rag/` |
| 6 | Ajan: model aracı seçer, Python hesaplar, model Türkçe açıklar. Üç modelde ortak JSON araç çağırma biçimi (formdaki B planı). | `src/agent/ajan.py` |
| 7 | 5 kategoride 50 test senaryosu, otomatik puanlama ve 5 hata sınıfı | `data/scenarios/`, `src/deney/` |
| 8 | Deney: 50 senaryo × 3 model × 3 tekrar, iki yönerge sürümüyle (v1, v2) | `experiments/results/rapor.md` |
| 9 | FastAPI sunucusu; telefon aynı ağdan tarayıcıyla bağlanıyor | `api/main.py` |
| 10 | Flutter mobil uygulaması, 8 ekran | `mobil/` |
| 11 | Uygulama kabul kontrolü: 72 cevap elle değerlendirildi; uygulama yönergesi v3 yazılıp yeniden ölçüldü | `experiments/results/uygulama_kontrolu.md` |
| 12 | 91 otomatik test, hepsi geçiyor. Açık erişimli veri kümesi açıklaması (CC BY 4.0). | `tests/`, `data/README.md` |

## 4. Deney sonuçları (yönerge v2, 450 çalıştırma)

| Model | Kural uygulama doğruluğu | Araç çağırma başarısı | İlgili madde gösterme | Ortanca süre | Bellek |
|---|---|---|---|---|---|
| LFM3-1.7B | **%62,7** | **%54,7** | **%53,3** | 3,2 sn | 1,2 GB |
| Qwen2.5-1.5B | %49,3 | %42,0 | %4,0 | 3,0 sn | 1,3 GB |
| Gemma 3 1B | %31,3 | %18,7 | %7,3 | 3,9 sn | 0,9 GB |

**Başlıca bulgular:**
- **En başarılı model LFM3.** Cevaplarında yönetmelik maddesi gösteren tek model.
- **Yönerge önemli.** v1'den v2'ye geçiş kural doğruluğunu üç modelde de 8 ile 13 puan artırdı.
- **Gemma'nın en büyük sorunu yanlış araç seçmesi** (150 çalıştırmada 91); var olmayan araç adları uyduruyor.
- **Qwen'in en büyük sorunu araç çağırmaması** (150 çalıştırmada 50); hesabı kendisi yapmaya çalışıyor.
- **En zor kategori GANO ve başarısız dersler**, **en kolay kategori mezuniyet koşulları**.
- Bütün modeller 4-bit (Q4_K_M), 1 GB civarı bellekle, internetsiz, yerelde çalışıyor.

## 5. Uygulama testi ve yönerge v3

Uygulamadaki 4 hazır soru, farklı profillerden 6 öğrenci için üç modele soruldu (model başına 24 cevap) ve Python sonucuyla karşılaştırıldı. Görülen hatalara göre yalnızca uygulamada kullanılan bir yönerge (v3) yazıldı. Deney kodu v2'de bırakıldı, böylece deney sonuçları tekrarlanabilir kaldı.

| Model | v2 | v3 |
|---|---|---|
| LFM3-1.7B | 14/24 | **21/24** |
| Qwen2.5-1.5B | 10/24 | **20/24** |
| Gemma 3 1B | 2/24 | **14/24** |

v3'te yapılan değişiklikler:
- araç parametrelerinin açıklamaları eklendi,
- soru türü → araç eşleştirmesi yazıldı,
- her araç için karar cümlesi Python sonucundan hazırlanıyor,
- mezun olabilen öğrenciye gerekçe veriliyor,
- boş parametreler temizleniyor ve hatalı biçimde tek tekrar deneme yapılıyor.

GANO sorusu üç modelde de 6/6 doğru. Kalan hatalar modellerin kendi sınırları: başarısız dersi olmayan öğrencide çelişkili ek cümleler yazmaları ve Gemma'nın AKTS sorusunda yanlış araç seçmesi.

## 6. Mobil uygulama

| Ekran | İşlev |
|---|---|
| Ana sayfa | Özet kutucukları, filtreler, sınıflara göre gruplanmış öğrenci kartları |
| Araştırma sonuçları | Deneyin grafikleri: genel karşılaştırma, kategoriler, hata türleri, örnek senaryolar, uygulama testi |
| Yeni öğrenci | Tek dokunuşla eklenen 5 hazır örnek öğrenci ya da JSON transkript |
| Durum | Mezuniyet kararı ve gerekçeleri, AKTS halkası, dönem ortalamaları grafiği |
| Transkript | Yarıyıllara göre dersler ve notlar |
| Ders planı | Mezuniyet eksiklerine göre ders önerisi ve plan kontrolü (AKTS, ön koşul, dönem) |
| Asistan | Her modelle ayrı sohbet; "Nasıl cevapladı?" paneli (bulunan maddeler, araç çağrısı, Python sonucu, cevap) |
| Karşılaştır | Aynı soru üç modele; Python'un doğru cevabı üstte, her model için araç ve sonuç doğruluğu |

**Gizlilik önlemi:** Model başka bir öğrenci numarası yazsa bile araç yalnızca seçili öğrenci için çalışıyor.

## 7. İkinci dönem planı

- **Yeni deney:** v3 yönergesiyle 450 çalıştırmalık deneyin tekrarlanması ve v2 ile karşılaştırılması.
- **Elle doğrulama:** Deney cevaplarından bir örneklemin elle doğrulanması; Türkçe cevap kalitesi için bir ölçüt hazırlanması.
- **Kurulabilir uygulama:** Android sürümü (APK) ve küçük bir kullanıcı denemesi.
- **Yazım:** Bulguların bitirme raporu ve makale metnine aktarılması.

## 8. Çalıştırma

Kurulum ve telefonda gösterme adımları: [`CALISTIRMA.md`](CALISTIRMA.md)
