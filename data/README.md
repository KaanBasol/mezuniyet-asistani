# Türkçe Mezuniyet Planlama Değerlendirme Veri Kümesi

Küçük dil modellerinin Türkçe üniversite yönetmeliklerini uygulama ve hesaplama araçlarını çağırma
başarılarını ölçmek için hazırlanmıştır (TÜBİTAK 2209-A, Karabük Üniversitesi Bilgisayar Mühendisliği).

**Kişisel veri içermez.** Tüm öğrenci transkriptleri Python ile sentetik olarak üretilmiştir; gerçek kişilere
ait kimlik veya akademik kayıt yoktur (6698 sayılı KVKK).

## İçerik

| Dosya / klasör | Açıklama |
|---|---|
| `transcripts/S001.json` … `S030.json` | 30 sentetik transkript, 5 profil × 6 öğrenci |
| `transcripts/ozet.csv` | Öğrencilerin özet tablosu (GANO, AKTS, profil) |
| `transcripts/ornek_S000.json` | Geliştirme için örnek öğrenci (deneyde kullanılmaz) |
| `scenarios/senaryolar.json` | 5 kategoride 50 test senaryosu |
| `scenarios/rag_gelistirme.json` | Bilgi getirme ayarları için 26 geliştirme sorusu (testten ayrı) |
| `processed/mufredat.json` | Bilgisayar Mühendisliği %30 İngilizce 2023 müfredatı (87 ders, ön koşullar) |
| `processed/parcalar.jsonl` | Yönetmeliklerin madde bazlı 111 parçası |

### Öğrenci profilleri
`basarili` (S001–S006), `basarisiz_dersli` (S007–S012), `eksik_akts` (S013–S018),
`on_kosul` (S019–S024), `mezuniyet` (S025–S030).

### Transkript alanları
`kod`, `ad`, `akts`, `yariyil`, `donem` (guz/bahar), `akademik_yil`, `harf`,
`basari_durumu` (Başarılı / Koşullu başarılı / Başarısız). Tekrar alınan dersler ayrı satırdır;
hesaplamada son not geçerlidir (Yönetmelik Madde 21/14).

### Senaryo alanları
`id`, `kategori`, `ogrenci_id`, `soru`, `ilgili_maddeler` (`belge:madde`), `beklenen_arac`,
`beklenen_parametreler`, `dogru_sonuc` (Python araçlarıyla hesaplanmış referans),
`cevap_kontrolleri` (model cevabında bulunması gereken olgular).

Kategoriler: AKTS ve ders yükü · GNO ve başarısız dersler · Ders ön koşulları ·
Mezuniyet koşulları · Birden fazla kuralın birlikte uygulanması (her biri 10 senaryo).

## Yeniden üretme
```powershell
.\.venv\Scripts\python.exe scripts\uret_transkriptler.py   # aynı tohumla aynı 30 transkript
.\.venv\Scripts\python.exe scripts\uret_senaryolar.py      # referans sonuçlar araçlardan
```

## Sınırlılıklar
- Kurallar Karabük Üniversitesi yönetmelik ve yönergelerinin 2026 sürümlerine göredir.
- GANO hesabında ağırlık olarak AKTS kullanılmıştır (Yönetmelik Madde 26).
- Ölçme ve Değerlendirme Yönergesi taranmış PDF olduğundan elle metne aktarılmıştır.
- Sonuçlar resmî akademik danışmanlık veya mezuniyet kararı yerine geçmez.

## Lisans
Veri kümesi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.tr) lisansıyla paylaşılır:
kaynak gösterilerek kullanılabilir ve uyarlanabilir. Yönetmelik metinlerinin telif ve kullanım hakları
Karabük Üniversitesi'ne aittir.

Atıf: Başol, K. (2026). *Türkçe Mezuniyet Planlama Değerlendirme Veri Kümesi*. Karabük Üniversitesi.
