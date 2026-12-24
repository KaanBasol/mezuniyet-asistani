# Mobil Uygulama Kabul Kontrolü — Hazır Soruların Elle Değerlendirilmesi

Tarih: 2026-12-12 · Betik: `scripts/uygulama_kontrolu.py` · Ham veriler: `uygulama_kontrolu.jsonl`
(ilk tur, uygulama düzeltmelerinden önce: `uygulama_kontrolu_ilk_tur.jsonl`)

**Amaç:** Asistan ekranındaki 4 hazır soruyu, farklı profillerden 6 öğrenci için üç modele sormak.
Cevapların doğruluğunu, Türkçeye uygunluğunu ve anlaşılırlığını elle değerlendirmek, uygulamadan
kaynaklanan hataları düzeltmek. Toplam 4 soru × 6 öğrenci × 3 model = **72 cevap**.

Öğrenciler: S001 (2. yarıyıl, başarılı), S008 (başarısız dersli, GANO 1,63), S014 (eksik AKTS, GANO 1,98),
S026 (mezun olabilir), S027 (240 AKTS, GANO 1,68), S028 (BSM488 FF, 10 AKTS eksik).

Not: Bu kontrol 50 senaryoluk deneyin yerine geçmez; uygulamanın gösterim kalitesini denetler.
Örneklem küçük olduğundan yüzdeler yalnızca yön gösterir.

## 1. Doğruluk (elle değerlendirme, doğru cevap sayısı / 6)

Doğru: kararı ve sayıyı araç sonucuyla uyumlu veriyor. Kısmen: bilgi doğru ama eksik ya da yanıltıcı sunuluyor.

| Soru | LFM3-1.7B | Qwen2.5-1.5B | Gemma3-1B |
|---|---|---|---|
| Mezun olabilir miyim? | **6** | **6** | 2 |
| Genel not ortalamam kaç? | 0 | 2 | 0 |
| Hangi derslerden kaldım? | 3 (+1 kısmen) | 0 | 0 |
| Mezuniyete kaç AKTS kaldı? | 5 | 1 | 0 |
| **Toplam (24)** | **14 (+1)** | **9** | **2** |

Sıralama deneydeki sonuçla aynıdır (LFM3 > Qwen > Gemma); en zor soru deneyde olduğu gibi GANO sorusudur.

## 2. Model bazında gözlemler

### LFM3-1.7B
- **Mezuniyet:** 6/6 doğru; cevaplar "Hayır, şu an mezun olamazsınız, çünkü …" kalıbında, eksik dersleri
  kod ve adla, eksik AKTS'yi sayıyla veriyor. Türkçe akıcı ve anlaşılır.
- **GANO:** 6/6 yanlış. Aracı `yariyil: 2` parametresiyle çağırıp **2. yarıyıl ortalamasını** genel
  ortalama gibi sunuyor (ör. S028 için 3,73; doğrusu 3,16) ya da araç çağırmadan tanım veriyor.
  Hata sınıfı: hatalı parametre / eksik araç çağırma.
- **Başarısız dersler:** S008, S014, S028 doğru ve eksiksiz. S026'da (GANO 2,56) DC notlu dersleri
  "başarısız" diye listeliyor; bu yanlış, çünkü GANO 2,00'nin üstündeyken DC geçer nottur. S027'de
  (GANO 1,68) DC derslerin tekrarı gerçekten gerekli, ama bunları "kaldığınız dersler" diye sunmak
  yanıltıcı (kısmen doğru). S001'de başarısız dersi yokken genel kural anlatıp soruyu geri soruyor.
- **Kalan AKTS:** 5/6 doğru; S008'de araç çağırmadan alakasız madde metni yazıyor.
- **Türkçe:** Genel olarak iyi; yazım hataları var: "ganza", "Gana" (GANO yerine), "kalınan AKTS",
  "sizleriniz", "Tekrar dameli". Başa "# Başlık" koyma eğilimi uygulamada temizleniyor.

### Qwen2.5-1.5B-Instruct
- **Mezuniyet:** 6/6 doğru karar. S027 cevabında cümle bozuk: "GANO 1.68 olmaksızın mezun olmak için en az
  2.00 not olmamalısınız" (karar doğru, anlatım hatalı).
- **GANO:** Aracı doğru çağırdığında doğru (S026: 2,56; S028: 3,16), ama "Genel not ortalamam" diye birinci
  tekil şahısla ve "3.16'ındır" gibi hatalı ekle yazıyor. Diğer 4 öğrencide (3'ünde araç çağırmadan) sayı
  vermeden "2,00'ye eşit veya daha yüksektir" diyor; bu S008, S014 ve S027 için **yanlış bilgi**
  (gerçek: 1,63, 1,98 ve 1,68).
- **Başarısız dersler:** 6/6 yanlış; her seferinde yanlış aracı (`gno_hesapla`) çağırıp ders türlerinin
  genel tanımını yazıyor. 4 cevapta aracı başka öğrencinin numarasıyla (S000, yönergedeki örnekten
  kopyalanmış) çağırmış; uygulama bunu düzeltti (aşağıya bakın).
- **Kalan AKTS:** Yalnızca S008 doğru ("Mezuniyete 195 AKTS kaldı."). Diğerlerinde araç çağırmadan anlamsız
  cümle: "Öğrencinin meydan okunan derslerin toplam AKTS toplamı 40'dır."

### Gemma-3-1B-IT
- Araç adını sık uyduruyor (`mezun_kontrol`); bu durumda cevap ya JSON hata metni ya da boş oluyor.
- Doğru araç çağrıldığında bile sonucu yanlış okuyor: 4 öğrenci için "Mezuniyete 240 AKTS kaldı"
  (gerekli toplamı kalan sanıyor); S027 için "mezun_olabilir: true" diye uydurma JSON yazıyor.
- GANO sorusunda araç çağırmadan her öğrenciye **"3.50"** diyor (uydurma sayı).
- Doğru cevapları (S026 "Elbette, mezun olabilirsin!", S028) "sen" hitabıyla ve ham değişken adlarıyla
  ("mezun_olabilir = true") yazıyor; resmî üsluba uymuyor.

## 3. Uygulamada bulunan ve düzeltilen hatalar

| Sorun | Örnek | Düzeltme |
|---|---|---|
| Cevap kısaltma kuralı içeriği siliyordu | LFM3, S028 başarısız dersler: yalnızca "# Basarisiz Dersler" görünüyordu | Baştaki başlık atılıyor, kalın yazılı listeler korunuyor; yalnızca sonraki "#" başlıklı tekrar bölümü kesiliyor (`api/main.py: cevap_sadelestir`) |
| Ham JSON ekranda görünüyordu | Gemma: `{"hata": "Bilinmeyen araç: mezun_kontrol"}` | JSON ayıklanıyor; yerine "Model cevabı Türkçe cümle yerine veri biçiminde (JSON) yazdı" uyarısı (12 cevap) |
| Model başka öğrencinin verisini isteyebiliyordu (gizlilik) | Qwen: `ogrenci_id: "S000"` | Uygulamada araç her zaman seçili öğrenci için çalışıyor; düzeltme cevabın altında gösteriliyor (4 cevap). Deneyde kapalı: model hatası ölçülmeye devam ediyor (`cevapla(..., ogrenci_sabit=True)`) |
| Geçersiz araç yeşil "doğru" etiketiyle görünüyordu | Gemma: `mezun_kontrol` | Kırmızı "geçersiz araç" etiketi (`arac_basarili` alanı) |
| Model değiştirince sohbet karışıyordu | — | Her modelin ayrı sohbet sayfası, hazır sorular her zaman görünür |

Modellerin kendi hataları (yanlış araç, yanlış parametre, yanlış yorum, Türkçe hataları) **bilinçli
olarak düzeltilmedi**: araştırmanın ölçtüğü şey bunlardır ve uygulamada modeller arasındaki farkı
göstermek için görünür kalmaları gerekir. Kesin değerler için uygulamanın **Durum** ekranı kullanılır;
bu ekrandaki tüm sayılar Python hesaplama araçlarından gelir ve dil modeli kullanmaz.

## 4. Otomatik kontrolün sınırlılığı

`scripts/uygulama_kontrolu.py` içindeki otomatik kontrol (sayı ve karar arama) elle değerlendirmenin
ön adımıdır. İki durumda yanıldığı görüldü ve elle düzeltildi: (1) başarısız dersi olmayan öğrencide
genel bilgi veren cevap "doğru" sayıldı (Qwen, S001); (2) ilk sürümde "0 AKTS" araması "240" içindeki
0'ı da buluyordu (düzeltildi). Tablo 1'deki sayılar elle değerlendirmeye dayanır.

## 5. 2. dönem için öneriler

1. **GANO sorusu:** Araç tanımında `yariyil` parametresinin yalnızca dönem ortalaması için olduğu daha açık
   yazılmalı; yönergedeki örnek öğrenci numarası (S000) kopyalanmayacak bir yer tutucuyla değiştirilmeli.
   Bu değişiklikler deney koşulunu değiştirdiği için yeni bir yönerge sürümü (v3) olarak 450 çalıştırmalık
   deneyle yeniden ölçülmeli.
2. **Gemma:** Araç adı doğrulaması ve "en yakın araç adı" önerisiyle bir kez yeniden deneme (araştırma
   sorusu olarak: küçük modellerde hata düzeltme döngüsünün katkısı).
3. **Türkçe kalite ölçütü:** "siz" hitabı, yazım hataları ve anlamsız cümleler için elle puanlama
   yönergesi hazırlanıp örneklem üzerinde iki değerlendiriciyle uygulanmalı.

## 6. Uygulama yönergesi v3 (2026-12-24)

Bu kontrolde görülen hatalar için yalnızca **mobil uygulamada** kullanılan bir yönerge sürümü (v3) yazıldı
(`src/agent/ajan.py`, `yonerge="v3"`). Deney sonuçları v2 ile alındığı için deney kodu v2'de kaldı; v2 metinleri
değiştirilmedi.

v3'teki değişiklikler:
- Araç listesinde parametre açıklamaları da verilir (LFM3 GANO sorusunda `yariyil` yazıyordu).
- Soru türü → araç eşleştirmesi yazılır (Qwen/Gemma yanlış veya uydurma araç seçiyordu).
- Örnekte S000 yerine öğrencinin kendi numarası kullanılır (Qwen örneği kopyalıyordu).
- Her araç için ilk cümle Python sonucundan hazırlanır; mezun olabilen öğrenciye gerekçe de verilir
  (gerekçe listesi boş olduğunda LFM3 yönerge metnini kopyalıyordu).
- Uygulama önlemleri (ekranda gösterilir): "yok" anlamında yazılan `false/null/0` parametreler atılır; araç
  çağrısı okunamazsa ya da cevap JSON olarak gelirse bir kez daha istenir; listede olmayan ama çok benzeyen
  araç adı en yakın geçerli araca çevrilir.

Aynı 72 soru v3 ile yeniden soruldu (`scripts/uygulama_kontrolu.py v3` → `uygulama_kontrolu_v3.jsonl`).
Otomatik kontrol, doğru cevap sayısı / 24:

| Model | v2 | v3 | Mezuniyet | GANO | Kaldığı dersler | Kalan AKTS |
|---|---|---|---|---|---|---|
| LFM3-1.7B | 14 | **21** | 6/6 | 6/6 | 3/6 | 6/6 |
| Qwen2.5-1.5B | 10 | **20** | 6/6 | 6/6 | 2/6 | 6/6 |
| Gemma-3-1B | 2 | **14** | 4/6 | 6/6 | 4/6 | 0/6 |

- GANO sorusu üç modelde de 6/6 (v2'de 0, 2 ve 0).
- 72 cevabın 10'unda bir adım ikinci kez istendi (6 araç adımı, 4 cevap adımı); araç adı düzeltmesi gerekmedi.
- Kalan hatalar: başarısız dersi olmayan öğrencide LFM3 ve Qwen doğru ilk cümleden sonra çelişkili ek cümleler
  yazıyor; Gemma "Kalan AKTS" sorusunda `akts_durumu` yerine `mezuniyet_kontrol` seçiyor (6/6) ve iki cevabı
  JSON olarak veriyor.
- Bu sayılar otomatik kontrolle elde edildi; v2 için yapılan elle değerlendirme v3 için 2. dönemde yapılacak.
