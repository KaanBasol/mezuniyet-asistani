# Deney Sonuçları

Toplam çalıştırma: **450** · Bilgi getirme Recall@5 (50 senaryo): **0.753**

## Genel karşılaştırma

| Model        |   Çalıştırma |   Kural uygulama doğruluğu (%) |   Araç çağırma başarısı (%) |   Doğru araç (%) |   Ort. yanıt süresi (sn) |   Ortanca yanıt süresi (sn) |   En yüksek bellek (MB) |
|:-------------|-------------:|-------------------------------:|----------------------------:|-----------------:|-------------------------:|----------------------------:|------------------------:|
| LFM3-1.7B    |          150 |                          51.33 |                       54.67 |            59.33 |                     4.2  |                        4.28 |                 1194.47 |
| Qwen2.5-1.5B |          150 |                          36.67 |                       39.33 |            42.67 |                     2.96 |                        2.6  |                 1303.73 |
| Gemma3-1B    |          150 |                          23.33 |                       18.67 |            27.33 |                     2.58 |                        2.49 |                  913.59 |

## Kategorilere göre kural uygulama doğruluğu (%)

| kategori                                  |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:------------------------------------------|------------:|---------------:|------------:|
| AKTS ve ders yükü                         |        56.7 |           50   |        33.3 |
| Birden fazla kuralın birlikte uygulanması |        43.3 |           30   |        26.7 |
| Ders ön koşulları                         |        40   |           36.7 |        20   |
| GNO ve başarısız dersler                  |        40   |           16.7 |         0   |
| Mezuniyet koşulları                       |        76.7 |           50   |        36.7 |

## Kategorilere göre araç çağırma başarısı (%)

| kategori                                  |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:------------------------------------------|------------:|---------------:|------------:|
| AKTS ve ders yükü                         |        43.3 |           40   |         0   |
| Birden fazla kuralın birlikte uygulanması |        60   |           26.7 |         3.3 |
| Ders ön koşulları                         |        33.3 |           66.7 |        20   |
| GNO ve başarısız dersler                  |        60   |           20   |         0   |
| Mezuniyet koşulları                       |        76.7 |           43.3 |        70   |

## Hata sınıfları (çalıştırma sayısı)

| hata_sinifi            |   LFM3-1.7B |   Qwen2.5-1.5B |   Gemma3-1B |
|:-----------------------|------------:|---------------:|------------:|
| eksik_arac_cagirma     |          39 |             53 |          18 |
| hatali_parametre       |           7 |              5 |          13 |
| yanlis_arac            |          22 |             33 |          91 |
| yanlis_sonuc_yorumlama |          19 |             21 |          19 |

## Üç tekrar arasındaki değişkenlik

| Model        |   Tekrar 1 (%) |   Tekrar 2 (%) |   Tekrar 3 (%) |   Std. sapma (puan) |   3 tekrarda aynı sonuç (%) |
|:-------------|---------------:|---------------:|---------------:|--------------------:|----------------------------:|
| LFM3-1.7B    |             56 |             56 |             42 |                6.6  |                          54 |
| Qwen2.5-1.5B |             32 |             42 |             36 |                4.11 |                          64 |
| Gemma3-1B    |             26 |             24 |             20 |                2.49 |                          74 |

## Grafikler

![Başarı oranları](grafikler/basari_oranlari.png)

![Kategori doğruluğu](grafikler/kategori_dogruluk.png)

![Yanıt süresi](grafikler/yanit_suresi.png)

![Hata sınıfları](grafikler/hata_siniflari.png)
