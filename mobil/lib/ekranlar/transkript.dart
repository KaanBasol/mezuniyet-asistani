import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

/// Transkript: dersler yarıyıllara göre gruplanır; harf notu başarı durumuna göre renklenir.
class TranskriptSekmesi extends StatefulWidget {
  const TranskriptSekmesi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<TranskriptSekmesi> createState() => _TranskriptSekmesiState();
}

class _TranskriptSekmesiState extends State<TranskriptSekmesi> {
  late Future<Map<String, dynamic>> _veri = api.ogrenci(widget.ogrenciId);

  @override
  Widget build(BuildContext context) => Yukleyici<Map<String, dynamic>>(
        gelecek: _veri,
        yenile: () => setState(() => _veri = api.ogrenci(widget.ogrenciId)),
        olustur: (o) {
          final dersler = (o['dersler'] as List).cast<Map<String, dynamic>>();
          final yariyillar = <int, List<Map<String, dynamic>>>{};
          for (final d in dersler) {
            yariyillar.putIfAbsent(d['yariyil'] as int, () => []).add(d);
          }
          final sirali = yariyillar.keys.toList()..sort();
          return ListView(padding: const EdgeInsets.only(top: 8, bottom: 24), children: [
            Card(
              child: ListTile(
                leading: const Icon(Icons.person_outline, color: Renk.ana),
                title: Text(o['aciklama'] ?? ''),
                subtitle: Text('${o['tamamlanan_yariyil']} yarıyıl · ${dersler.length} ders kaydı · '
                    'GANO ${sayi(o['gano'])}'),
              ),
            ),
            for (final yy in sirali.reversed)
              Card(
                clipBehavior: Clip.antiAlias,
                child: ExpansionTile(
                  initiallyExpanded: yy == sirali.last,
                  shape: const Border(),
                  title: Text('$yy. yarıyıl', style: const TextStyle(fontWeight: FontWeight.w700)),
                  subtitle: Text(_yariyilOzeti(yariyillar[yy]!)),
                  children: [for (final d in yariyillar[yy]!) _DersSatiri(d: d)],
                ),
              ),
          ]);
        },
      );

  String _yariyilOzeti(List<Map<String, dynamic>> d) {
    final akts = d.fold<num>(0, (t, x) => t + ((x['akts'] as num?) ?? 0));
    final donem = d.first['donem'] == 'guz' ? 'Güz' : 'Bahar';
    final yil = d.first['akademik_yil'] ?? '';
    final kalan = d.where((x) => x['basari_durumu'] == 'Başarısız').length;
    return '$yil $donem · ${d.length} ders · $akts AKTS${kalan > 0 ? ' · $kalan başarısız' : ''}';
  }
}

class _DersSatiri extends StatelessWidget {
  const _DersSatiri({required this.d});
  final Map<String, dynamic> d;

  @override
  Widget build(BuildContext context) {
    final renk = Renk.notRengi(d['basari_durumu'] as String?);
    return ListTile(
      dense: true,
      title: Text('${d['ad'] ?? d['kod']}', style: const TextStyle(fontWeight: FontWeight.w500)),
      subtitle: Text('${d['kod']} · ${d['akts']} AKTS · ${d['basari_durumu'] ?? ''}'),
      trailing: Container(
        width: 44,
        padding: const EdgeInsets.symmetric(vertical: 6),
        decoration: BoxDecoration(color: renk.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
        child: Text('${d['harf']}',
            textAlign: TextAlign.center, style: TextStyle(color: renk, fontWeight: FontWeight.w800)),
      ),
    );
  }
}
