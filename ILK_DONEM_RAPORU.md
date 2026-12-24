# Birinci Dönem İlerleme Raporu

**Proje:** Küçük Dil Modellerinin Türkçe Üniversite Yönetmeliklerini Uygulama ve Araç Çağırma
Başarımlarının Karşılaştırılması: Ajan Tabanlı Mezuniyet Planlama Asistanı Örneği
**Öğrenci:** Kaan Başol, Karabük Üniversitesi Bilgisayar Mühendisliği (TÜBİTAK 2209-A önerisi)
**Kaynak kod:** https://github.com/KaanBasol/mezuniyet-asistani

## 1. Özet

Birinci dönemde öneri formundaki sistemin tamamı çalışır hâle getirildi. Sistem iki kısımdan oluşuyor:

- **Mezuniyet planlama asistanı:** Öğrencinin sorusuna, KBÜ yönetmeliğine dayanarak cevap veriyor. Hesapları Python araçlarıyla yapıyor.
- **Mobil uygulama:** Telefondan kullanılan bir Flutter uygulaması.

Formdaki üç küçük dil modeli (LFM3-1.7B, Qwen2.5-1.5B, Gemma 3 1B) 50 senaryoluk bir deneyle karşılaştırıldı. Deney iki kez yapıldı, toplam 900 çalıştırma (her biri 450). Sonuçlar raporlandı.

## 2. Tamamlanan çalışmalar

| # | Çalışma | Çıktı |
|---|---|---|
| 1 | KBÜ Önlisans-Lisans Yönetmeliği, ölçme-değerlendirme yönergesi ve Bilgisayar Mühendisliği müfredatı toplandı | `data/raw/` |
| 2 | Müfredat yapılandırıldı: 87 ders, AKTS, yarıyıl, ön koşul, seçmeli grupları | `data/processed/mufredat.json` |
| 3 | Yönetmelik kurallarını uygulayan 6 Python aracı yazıldı: AKTS, GANO, ön koşul, mezuniyet, ders yükü, başarısız dersler | `src/tools/` |
| 4 | 30 sentetik öğrenci transkripti üretildi, 5 farklı öğrenci profiliyle. Gerçek öğrenci verisi kullanılmadı (KVKK). | `data/transcripts/` |
| 5 | RAG kuruldu: yönetmelik 111 madde parçasına bölündü, BGE-M3 vektörleri ChromaDB'de tutuluyor. Geliştirme setinde Recall@5 = 0,923. | `src/rag/` |
| 6 | Ajan yazıldı: model aracı seçer, araç hesaplar, model sonucu Türkçe açıklar. Gemma'nın yerleşik araç çağırma desteği olmadığı için üç modelde de ortak JSON biçimi kullanıldı (formdaki B planı). | `src/agent/ajan.py` |
| 7 | 5 kategoride 50 test senaryosu ve otomatik puanlama hazırlandı. Hata sınıfları: yanlış araç, eksik araç, hatalı parametre, yanlış yorum, yanlış kural. | `data/scenarios/`, `src/deney/` |
| 8 | Deney çalıştırıldı: 50 senaryo × 3 model × 3 tekrar, iki cevap yönergesi sürümüyle (v1, v2) | `experiments/results/rapor.md` |
| 9 | FastAPI sunucusu yazıldı | `api/main.py` |
| 10 | Flutter mobil uygulaması yapıldı, 7 ekran. Telefondan aynı Wi-Fi üzerinden açılıyor. | `mobil/` |
| 11 | Uygulama kabul kontrolü yapıldı: 72 model cevabı elle değerlendirildi (doğruluk, Türkçe, anlaşılırlık). Bulunan hatalar düzeltildi. | `experiments/results/uygulama_kontrolu.md` |
| 12 | 81 otomatik test yazıldı, hepsi geçiyor. Açık erişimli veri kümesi açıklaması hazırlandı (CC BY 4.0). | `tests/`, `data/README.md` |

## 3. Deney sonuçları (yönerge v2, 450 çalıştırma)

| Model | Kural uygulama doğruluğu | Araç çağırma başarısı | İlgili madde gösterme | Ortanca süre | Bellek |
|---|---|---|---|---|---|
| LFM3-1.7B | **%62,7** | **%54,7** | **%53,3** | 3,2 sn | 1,2 GB |
| Qwen2.5-1.5B | %49,3 | %42,0 | %4,0 | 3,0 sn | 1,3 GB |
| Gemma 3 1B | %31,3 | %18,7 | %7,3 | 3,9 sn | 0,9 GB |

**Başlıca bulgular:**
- **En başarılı model LFM3.** Her kategoride önde ya da öndekilere yakın. Cevaplarında yönetmelik maddesi gösteren tek model o.
- **Cevap yönergesi önemli.** Yönergeyi iyileştirmek (v1'den v2'ye) kural doğruluğunu üç modelde de 8 ile 13 puan artırdı. Sonucu yanlış yorumlama hataları yaklaşık yarıya indi.
- **Gemma'nın en büyük sorunu yanlış araç seçmesi** (150 çalıştırmada 91). Var olmayan araç adları uyduruyor.
- **Qwen'in en büyük sorunu araç çağırmaması** (150 çalıştırmada 50). Hesabı kendisi yapmaya çalışıyor.
- **En zor kategori GANO ve başarısız dersler** (Gemma %0). **En kolay kategori mezuniyet koşulları** (LFM3 %80).
- Bütün modeller 4-bit (Q4_K_M) nicemlemeyle, 1 GB civarı bellekle, internet gerekmeden yerelde çalışıyor.

Tablo ve grafiklerin tamamı: [`experiments/results/rapor.md`](experiments/results/rapor.md)

## 4. Mobil uygulama

| Ekran | İşlev |
|---|---|
| Ana sayfa | Özet kutucukları, filtreler ve sınıflara göre gruplanmış öğrenci kartları |
| Durum | Mezuniyet kararı ve gerekçeleri, AKTS halkası, dönem ortalamaları grafiği |
| Transkript | Yarıyıllara göre dersler ve notlar |
| Ders planı | Mezuniyet eksiklerine göre ders önerisi. Seçilen planın yönetmeliğe uygunluğu kontrol edilir (AKTS sınırı, ön koşul, açıldığı dönem). |
| Asistan | Üç modelle ayrı ayrı sohbet: hazır sorular, araç ve hata etiketleri, "Nasıl cevapladı?" paneli (bulunan maddeler, modelin araç çağrısı, Python sonucu, cevap) |
| Karşılaştır | Aynı soru üç modele sorulur; Python'un doğru cevabı üstte, her modelin araç ve sonuç doğruluğu ile süresi yan yana |
| Transkript yükle | Yeni transkriptin JSON olarak yüklenmesi |

**Gizlilik önlemi:** Uygulamada model başka bir öğrenci numarası yazsa bile araç yalnızca seçili öğrenci için çalışıyor.

## 5. İkinci dönem planı

- Cevap yönergesi v3 (GANO aracı açıklaması iyileştirilecek) ve yeni bir deney.
- Deney örnekleminin elle doğrulanması. Türkçe cevap kalitesi için bir değerlendirme ölçütü hazırlanması.
- Uygulamanın telefona kurulabilir Android sürümünün (APK) hazırlanması ve kullanıcı denemesi.
- Bulguların rapor ve makale metnine aktarılması.

## 6. Çalıştırma

Kurulum ve telefonda gösterme adımları: [`CALISTIRMA.md`](CALISTIRMA.md)
