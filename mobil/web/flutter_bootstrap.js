{{flutter_js}}
{{flutter_build_config}}

// Service worker kullanılmaz: uygulama sık güncellendiği için telefonda eski sürüm önbellekte kalmasın.
// Daha önce kaydedilmiş bir service worker varsa kaldırılır.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then((kayitlar) => kayitlar.forEach((k) => k.unregister()));
}
_flutter.loader.load();
