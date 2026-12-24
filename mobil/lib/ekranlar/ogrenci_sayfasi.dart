import 'package:material_ui/material_ui.dart';

import 'asistan.dart';
import 'ders_plani.dart';
import 'durum.dart';
import 'karsilastir.dart';
import 'transkript.dart';

/// Bir öğrencinin sayfası: alttaki beş sekme (TÜBİTAK formu 2.6'daki ekranlar).
class OgrenciSayfasi extends StatefulWidget {
  const OgrenciSayfasi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<OgrenciSayfasi> createState() => _OgrenciSayfasiState();
}

class _OgrenciSayfasiState extends State<OgrenciSayfasi> {
  int _sekme = 0;
  static const _basliklar = ['Mezuniyet durumu', 'Transkript', 'Ders planı', 'Asistan', 'Model karşılaştırma'];

  @override
  Widget build(BuildContext context) {
    final sekmeler = [
      DurumSekmesi(ogrenciId: widget.ogrenciId, asistanaGit: () => setState(() => _sekme = 3)),
      TranskriptSekmesi(ogrenciId: widget.ogrenciId),
      DersPlaniSekmesi(ogrenciId: widget.ogrenciId),
      AsistanSekmesi(ogrenciId: widget.ogrenciId),
      KarsilastirSekmesi(ogrenciId: widget.ogrenciId),
    ];
    return Scaffold(
      appBar: AppBar(
        title: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(widget.ogrenciId, style: const TextStyle(fontWeight: FontWeight.w700)),
          Text(_basliklar[_sekme], style: const TextStyle(fontSize: 12, color: Colors.white70)),
        ]),
      ),
      // Sekmeler arasında geçişte durum korunur (ör. sohbet geçmişi kaybolmaz)
      body: IndexedStack(index: _sekme, children: sekmeler),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _sekme,
        onDestinationSelected: (i) => setState(() => _sekme = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.school_outlined), selectedIcon: Icon(Icons.school), label: 'Durum'),
          NavigationDestination(
              icon: Icon(Icons.receipt_long_outlined), selectedIcon: Icon(Icons.receipt_long), label: 'Transkript'),
          NavigationDestination(
              icon: Icon(Icons.edit_calendar_outlined), selectedIcon: Icon(Icons.edit_calendar), label: 'Ders planı'),
          NavigationDestination(
              icon: Icon(Icons.chat_bubble_outline), selectedIcon: Icon(Icons.chat_bubble), label: 'Asistan'),
          NavigationDestination(
              icon: Icon(Icons.compare_arrows_outlined), selectedIcon: Icon(Icons.compare_arrows), label: 'Karşılaştır'),
        ],
      ),
    );
  }
}
