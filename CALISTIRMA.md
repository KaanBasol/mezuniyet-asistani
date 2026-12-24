# Projeyi Baştan Açma ve Çalıştırma

Bilgisayar yeni açıldığında projeyi göstermek için bu adımları sırayla izle.

## 0. Ollama açık mı?
Ollama, Windows açılınca kendiliğinden başlar. Sağ alttaki gizli simgelerde (˄) lama simgesi görünüyorsa
açıktır. Görünmüyorsa Başlat menüsünden **Ollama**'yı aç.

## 1. VS Code'da projeyi aç
Başlat → **PowerShell** → şunu yapıştır:
```powershell
code C:\Users\ASUS\Documents\mezuniyet-asistani
```

## 2. Sunucuyu başlat (1. terminal)
VS Code'da üst menü **Terminal → New Terminal**. Alttaki terminale:
```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```
`Uvicorn running on http://0.0.0.0:8000` yazınca hazırdır. **Bu terminali kapatma.**
Sunucu açılırken üç model arka planda belleğe yüklenir (yaklaşık 30 sn); bundan sonra ilk soru da birkaç saniyede cevaplanır. Modeller 30 dakika kullanılmazsa bellekten çıkar.

- Uygulama: Chrome'da **http://localhost:8000** (mobil uygulama derlenmişse açılır)
- API deneme sayfası: **http://localhost:8000/docs**

## 3. Telefonda göstermek
Telefon ve bilgisayar **aynı Wi-Fi ağında** olmalı (okulda eduroam yerine telefonun hotspot'u en kolayı:
bilgisayarı telefonun hotspot'una bağla).

1. Bilgisayarın IP adresini bul (yeni bir PowerShell'de):
   ```powershell
   (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169)' }).IPAddress
   ```
   Örneğin `192.168.1.23` çıkar.
2. Telefonun tarayıcısında (Chrome/Safari) aç: **http://192.168.1.23:8000**
3. Uygulama telefonda açılır. Chrome menüsü → **Ana ekrana ekle** dersen gerçek uygulama gibi simgesi olur.

**Açılmıyorsa — Windows güvenlik duvarı:** İlk açılışta Windows "Python'un ağa erişmesine izin ver" diye
sorarsa **Özel ağlar**'ı işaretleyip izin ver. Sormadıysa ve telefon bağlanamıyorsa, **Yönetici olarak**
açılmış PowerShell'de bu komut 8000 numaralı kapıyı yalnızca özel ağlar için açar (bu bir güvenlik
ayarıdır, kararını sen ver; sunum bitince aşağıdaki silme komutuyla kapatabilirsin):
```powershell
New-NetFirewallRule -DisplayName "Mezuniyet Asistani 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
```
```powershell
Remove-NetFirewallRule -DisplayName "Mezuniyet Asistani 8000"
```

## 4. Mobil uygulamayı yeniden derlemek (kodu değiştirdiysen)
```powershell
cd mobil
flutter build web --base-href /app/
```
Derleme `mobil/build/web` klasörüne yazılır; sunucu bunu kendiliğinden sunar (sunucuyu yeniden başlat).

Geliştirirken anında görmek için: `cd mobil` → `flutter run -d chrome` (kapatmak için **q**).

## 5. Uygulamanın ekranları
| Ekran | Ne gösterir | Arkada ne çalışır |
|---|---|---|
| Ana sayfa | Özet kutucukları, filtreler, sınıflara göre öğrenci kartları (GANO ve AKTS halkası) | Python hesaplama araçları |
| Transkript yükle | JSON transkript yapıştır / örnek şablon | Kontrol + kayıt (`POST /transkript`) |
| Durum | Mezuniyet kararı ve nedenleri, AKTS halkası, GANO, dönem grafiği, tekrar alınacak dersler | Python araçları (model yok, kesin sonuç) |
| Transkript | Yarıyıllara göre dersler, harf notu, AKTS, başarı durumu | — |
| Ders planı | Ders seç → "Planı kontrol et": AKTS sınırı, ön koşul, üst yarıyıl kuralları | `ders_yuku_kontrol` aracı |
| Asistan | Soru → küçük dil modeli cevabı; model seçimi; "Nasıl cevapladı?" paneliyle 4 adım | RAG + dil modeli + araç çağırma |
| Karşılaştır | Aynı soru üç modele; doğru cevap ve her modelin araç/sonuç doğruluğu | Araştırmanın canlı gösterimi |
| Araştırma sonuçları (ana sayfadaki kart) | 450 çalıştırmalık deneyin grafikleri ve uygulama testi | Deney sonuçları |
| Yeni öğrenci (sağ alttaki düğme) | Tek dokunuşla hazır örnek öğrenci ekleme | Transkript yükleme |

## 6. Hocaya gösterilecek dosyalar
| Dosya | Ne anlatılır |
|---|---|
| `README.md` | Proje özeti, ilerleme, sonuçlar (önizleme: **Ctrl+Shift+V**) |
| `data/README.md` | Açık erişimli veri kümesinin açıklaması ve lisansı |
| `data/transcripts/S028.json` | Sentetik öğrenci transkripti (gerçek veri yok) |
| `src/rag/parcalama.py` | Yönetmeliklerin maddelere bölünmesi |
| `src/tools/hesaplama.py` | GNO / AKTS / ön koşul / mezuniyet hesapları |
| `src/agent/ajan.py` | Modelin araç seçmesi ve cevap yazması |
| `data/scenarios/senaryolar.json` | 50 test sorusu ve doğru cevapları |
| `experiments/results/rapor.md` | 450 çalıştırmalık deney sonuçları ve grafikler |

## 7. Kapatma
Sunucu terminalinde **Ctrl + C**, sonra VS Code'u kapat.

## Sorun çıkarsa
- **Uygulamada "Sunucuya bağlanılamadı":** 2. adımdaki sunucu çalışıyor mu? Telefondaysan aynı Wi-Fi'da
  mısın, IP doğru mu? Uygulamada sağ üstteki ⚙ simgesinden sunucu adresini elle girebilirsin.
- **Asistan cevabı geç geliyor:** İlk soru modeli belleğe yüklediği için 10–20 sn sürebilir, sonrakiler hızlanır.
- **VS Code'da çok sayıda kırmızı hata:** Ctrl+Shift+P → `Flutter: Get Packages`, sonra
  `Dart: Restart Analysis Server`.
- **Testleri çalıştırmak:** `.\.venv\Scripts\python.exe -m pytest` (tümü geçmeli).
