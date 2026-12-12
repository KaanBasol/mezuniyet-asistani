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
.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```
`Uvicorn running on http://127.0.0.1:8000` yazınca hazırdır. **Bu terminali kapatma.**

Deneme sayfası: Chrome'da **http://localhost:8000** → `POST /sor` → Try it out → Execute.

## 3. Mobil uygulamayı aç (2. terminal)
Terminal panelinin sağ üstündeki **+** düğmesiyle ikinci bir terminal aç ve şunu yapıştır:
```powershell
cd mobil
flutter run -d chrome
```
İlk açılış 1–2 dakika sürer. Chrome'da uygulama açılır: bir öğrenci seç → soru yaz → gönder.
Sağ üstten model seçilebilir (LFM3 / Qwen2.5 / Gemma 3).

Uygulamayı kapatmak için bu terminalde **q** tuşuna bas.

## 4. Hocaya gösterilecek dosyalar
| Dosya | Ne anlatılır |
|---|---|
| `README.md` | Proje özeti, ilerleme, ilk sonuçlar (önizleme: **Ctrl+Shift+V**) |
| `data/transcripts/S028.json` | Sentetik öğrenci transkripti (gerçek veri yok) |
| `src/rag/parcalama.py` | Yönetmeliklerin maddelere bölünmesi |
| `src/tools/hesaplama.py` | GNO / AKTS / ön koşul / mezuniyet hesapları |
| `src/agent/ajan.py` | Modelin araç seçmesi ve cevap yazması |
| `data/scenarios/senaryolar.json` | 50 test sorusu ve doğru cevapları |
| `experiments/results/rapor.md` | 450 çalıştırmalık deney sonuçları ve grafikler |

## 5. Kapatma
Her iki terminalde **Ctrl + C** (Flutter terminalinde **q**), sonra VS Code'u kapat.

## Sorun çıkarsa
- **"Bağlanılamadı" hatası (mobil):** 2. adımdaki sunucu çalışıyor mu kontrol et.
- **VS Code'da çok sayıda kırmızı hata:** Ctrl+Shift+P → `Flutter: Get Packages`, sonra
  `Dart: Restart Analysis Server`.
- **Testleri çalıştırmak:** `.\.venv\Scripts\python.exe -m pytest` (73 test geçmeli).
