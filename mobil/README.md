# Mobil prototip (Flutter)

Bilgisayardaki FastAPI sunucusuna bağlanan iki ekranlı uygulama: öğrenci seçimi ve soru-cevap
(cevabın dayandığı araç ve yönetmelik maddeleri gösterilir). Deneyler bilgisayarda yapılır;
uygulama yalnızca kullanım senaryosunu göstermek içindir (TÜBİTAK formu, risk 5).

> Henüz derlenip denenmedi: bu bilgisayarda Flutter SDK kurulu değil.

## Çalıştırma
1. Flutter SDK'yı kurun: https://docs.flutter.dev/get-started/install/windows
2. Platform dosyalarını oluşturun ve paketleri indirin:
   ```powershell
   cd mobil
   flutter create --platforms=android,windows .
   flutter pub get
   ```
3. Sunucuyu başlatın (proje kökünde):
   `.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 0.0.0.0 --port 8000`
4. `flutter run`: Emülatörde varsayılan adres `http://10.0.2.2:8000`'dir. Gerçek telefonda sağ üstteki ⚙
   simgesinden bilgisayarın Wi-Fi IP adresini girin. Android'de düz HTTP için
   `android/app/src/main/AndroidManifest.xml` içindeki `<application>` etiketine
   `android:usesCleartextTraffic="true"` ekleyin.
