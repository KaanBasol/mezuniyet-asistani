import 'package:material_ui/material_ui.dart';

import 'tema.dart';

/// Sunucudan veri beklerken / hata olduğunda ortak görünüm.
class Yukleyici<T> extends StatelessWidget {
  const Yukleyici({super.key, required this.gelecek, required this.olustur, this.yenile});
  final Future<T> gelecek;
  final Widget Function(T veri) olustur;
  final VoidCallback? yenile;

  @override
  Widget build(BuildContext context) => FutureBuilder<T>(
        future: gelecek,
        builder: (context, s) {
          if (s.hasError) return HataKutusu(mesaj: '${s.error}', yenile: yenile);
          if (!s.hasData) return const Center(child: CircularProgressIndicator());
          return olustur(s.data as T);
        },
      );
}

class HataKutusu extends StatelessWidget {
  const HataKutusu({super.key, required this.mesaj, this.yenile});
  final String mesaj;
  final VoidCallback? yenile;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.cloud_off, size: 56, color: Colors.grey),
            const SizedBox(height: 12),
            const Text('Sunucuya bağlanılamadı', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
            const SizedBox(height: 8),
            Text('Bilgisayarda sunucunun açık olduğundan ve aynı Wi-Fi ağında olduğunuzdan emin olun.\n\n$mesaj',
                textAlign: TextAlign.center, style: const TextStyle(color: Colors.black54)),
            if (yenile != null) ...[
              const SizedBox(height: 16),
              FilledButton.icon(onPressed: yenile, icon: const Icon(Icons.refresh), label: const Text('Tekrar dene')),
            ],
          ]),
        ),
      );
}

/// Kısa renkli etiket (harf notu, durum vb.)
class Etiket extends StatelessWidget {
  const Etiket(this.metin, {super.key, required this.renk, this.ikon});
  final String metin;
  final Color renk;
  final IconData? ikon;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(color: renk.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(20)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          if (ikon != null) ...[Icon(ikon, size: 14, color: renk), const SizedBox(width: 4)],
          Text(metin, style: TextStyle(color: renk, fontWeight: FontWeight.w600, fontSize: 12)),
        ]),
      );
}

/// Kart başlığı
class Baslik extends StatelessWidget {
  const Baslik(this.metin, {super.key, this.ikon});
  final String metin;
  final IconData? ikon;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 6),
        child: Row(children: [
          if (ikon != null) ...[Icon(ikon, size: 18, color: Renk.ana), const SizedBox(width: 8)],
          Text(metin, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: Renk.ana)),
        ]),
      );
}

/// Ondalık sayıyı Türkçe biçimde yazar: 2.13 -> "2,13"
String sayi(num? x, [int basamak = 2]) => x == null ? '-' : x.toStringAsFixed(basamak).replaceAll('.', ',');

/// Modelin bazen eklediği Markdown işaretlerini (**, #, madde imi) ekranda göstermemek için temizler.
String duzMetin(String s) => s
    .replaceAll(RegExp(r'\*\*|__'), '')
    .replaceAll(RegExp(r'^#+\s*', multiLine: true), '')
    .replaceAll(RegExp(r'^\s*[-*]\s+', multiLine: true), '• ');
