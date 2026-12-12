# Deney Sonuçları

Toplam çalıştırma: **450** · Bilgi getirme Recall@5 (50 senaryo): **0.753**

## Genel karşılaştırma

| Model        |   Çalıştırma |   Kural uygulama doğruluğu (%) |   Araç çağırma başarısı (%) |   Doğru araç (%) |   Ort. yanıt süresi (sn) |   Ortanca yanıt süresi (sn) |   En yüksek bellek (MB) |
|:-------------|-------------:|-------------------------------:|----------------------------:|-----------------:|-------------------------:|----------------------------:|------------------------:|
| LFM3-1.7B    |          150 |                          62.67 |                       54.67 |            59.33 |                     3.34 |                        3.19 |                 1194.47 |
| Qwen2.5-1.5B |          150 |                          49.33 |                       42    |            45.33 |                     3.18 |                        3.04 |                 1303.73 |
| Gemma3-1B    |          150 |                          31.33 |                       18.67 |            27.33 |                     3.69 |                        3.91 |                  913.59 |

## Kategorilere göre kural uygulama doğruluğu (%)

| kategori                                  |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:------------------------------------------|------------:|---------------:|------------:|
| AKTS ve ders yükü                         |        73.3 |           56.7 |        40   |
| Birden fazla kuralın birlikte uygulanması |        63.3 |           33.3 |        23.3 |
| Ders ön koşulları                         |        56.7 |           80   |        36.7 |
| GNO ve başarısız dersler                  |        40   |           20   |         0   |
| Mezuniyet koşulları                       |        80   |           56.7 |        56.7 |

## Kategorilere göre araç çağırma başarısı (%)

| kategori                                  |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:------------------------------------------|------------:|---------------:|------------:|
| AKTS ve ders yükü                         |        43.3 |           40   |         0   |
| Birden fazla kuralın birlikte uygulanması |        60   |           30   |         3.3 |
| Ders ön koşulları                         |        33.3 |           66.7 |        20   |
| GNO ve başarısız dersler                  |        60   |           30   |         0   |
| Mezuniyet koşulları                       |        76.7 |           43.3 |        70   |

## Hata sınıfları (çalıştırma sayısı)

| hata_sinifi            |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:-----------------------|------------:|---------------:|------------:|
| eksik_arac_cagirma     |          39 |             50 |          18 |
| hatali_parametre       |           7 |              5 |          13 |
| yanlis_arac            |          22 |             32 |          91 |
| yanlis_kural           |           9 |              0 |           0 |
| yanlis_sonuc_yorumlama |          10 |              5 |          11 |

## Üç tekrar arasındaki değişkenlik

| Model        |   Tekrar 1 (%) |   Tekrar 2 (%) |   Tekrar 3 (%) |   Std. sapma (puan) |   3 tekrarda aynı sonuç (%) |
|:-------------|---------------:|---------------:|---------------:|--------------------:|----------------------------:|
| LFM3-1.7B    |             64 |             68 |             56 |                4.99 |                          66 |
| Qwen2.5-1.5B |             40 |             56 |             52 |                6.8  |                          56 |
| Gemma3-1B    |             38 |             32 |             24 |                5.73 |                          68 |

## Cevapta dayanılan yönetmelik maddesi

Cevapta gösterilen madde numarası, senaryonun ilgili maddelerinden biriyse "ilgili" sayılır.

| Model        |   İlgili madde gösterildi (%) |   İlgisiz madde (%) |   Madde gösterilmedi (%) |
|:-------------|------------------------------:|--------------------:|-------------------------:|
| LFM3-1.7B    |                          53.3 |                23.3 |                     23.3 |
| Qwen2.5-1.5B |                           4   |                 3.3 |                     92.7 |
| Gemma3-1B    |                           7.3 |                 6   |                     86.7 |

## Bilgi getirmenin doğru cevaba katkısı (kural uygulama doğruluğu, %)

| Model        |   İlgili madde getirildi |   İlgili madde getirilemedi |
|:-------------|-------------------------:|----------------------------:|
| LFM3-1.7B    |                     61.9 |                        66.7 |
| Qwen2.5-1.5B |                     46.8 |                        62.5 |
| Gemma3-1B    |                     28.6 |                        45.8 |

## Cevap yönergesi sürüm karşılaştırması (v1 → v2)

v1: kısa yönerge (2026-12-10); v2: karar ve cümle yapısı belirtilen yönerge (2026-12-12). Ayrıntı: experiments/deney_ayarlari.json

| Model        |   Kural doğruluğu v1 (%) |   Kural doğruluğu v2 (%) |   Araç başarısı v1 (%) |   Araç başarısı v2 (%) |   Yorum hatası v1 |   Yorum hatası v2 |
|:-------------|-------------------------:|-------------------------:|-----------------------:|-----------------------:|------------------:|------------------:|
| LFM3-1.7B    |                     51.3 |                     62.7 |                   54.7 |                   54.7 |                19 |                10 |
| Qwen2.5-1.5B |                     36.7 |                     49.3 |                   39.3 |                   42   |                21 |                 5 |
| Gemma3-1B    |                     23.3 |                     31.3 |                   18.7 |                   18.7 |                19 |                11 |

## Model sürümleri ve nicemleme

| Model        | Ollama etiketi   | Parametre   | Nicemleme   | Biçim   | Aile   |
|:-------------|:-----------------|:------------|:------------|:--------|:-------|
| LFM3-1.7B    | lfm3:1.7b        | 1.7B        | Q4_K_M      | gguf    | lfm3   |
| Qwen2.5-1.5B | qwen2.5:1.5b     | 1.5B        | Q4_K_M      | gguf    | qwen2  |
| Gemma3-1B    | gemma3:1b        | 999.89M     | Q4_K_M      | gguf    | gemma3 |

## Grafikler

![Başarı oranları](grafikler/basari_oranlari.png)

![Kategori doğruluğu](grafikler/kategori_dogruluk.png)

![Yanıt süresi](grafikler/yanit_suresi.png)

![Hata sınıfları](grafikler/hata_siniflari.png)
