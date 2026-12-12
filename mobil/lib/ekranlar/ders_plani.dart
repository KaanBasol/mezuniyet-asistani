import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

/// Ders planlama: öğrenci henüz geçmediği derslerden seçer; plan yönetmeliğe göre Python ile kontrol edilir
/// (AKTS sınırları, ön koşullar, üst yarıyıldan ders alma, başarısız derslerin önceliği).
class DersPlaniSekmesi extends StatefulWidget {
  const DersPlaniSekmesi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<DersPlaniSekmesi> createState() => _DersPlaniSekmesiState();
}

class _DersPlaniSekmesiState extends State<DersPlaniSekmesi> {
  late Future<List<dynamic>> _veri = _getir();
  final _secili = <String>{};
  Map<String, dynamic>? _sonuc;
  bool _kontrolEdiliyor = false;
  String _filtre = 'Önerilen';

  Future<List<dynamic>> _getir() => Future.wait([api.mufredat(), api.ogrenci(widget.ogrenciId)]);

  Future<void> _kontrolEt() async {
    setState(() => _kontrolEdiliyor = true);
    try {
      _sonuc = await api.dersPlani(widget.ogrenciId, _secili.toList());
    } catch (e) {
      _sonuc = {'hata': '$e'};
    }
    setState(() => _kontrolEdiliyor = false);
  }

  @override
  Widget build(BuildContext context) => Yukleyici<List<dynamic>>(
        gelecek: _veri,
        yenile: () => setState(() => _veri = _getir()),
        olustur: (v) {
          final mufredat = (v[0] as List).cast<Map<String, dynamic>>();
          final ogr = v[1] as Map<String, dynamic>;
          final sonNot = <String, String>{};
          for (final d in (ogr['dersler'] as List)) {
            sonNot[d['kod']] = d['basari_durumu'] ?? '';
          }
          final gecilen = sonNot.entries.where((e) => e.value != 'Başarısız').map((e) => e.key).toSet();
          final sonraki = ((ogr['tamamlanan_yariyil'] as int?) ?? 0) + 1;
          final donem = sonraki.isOdd ? 'güz' : 'bahar';
          final adaylar = mufredat.where((d) => !gecilen.contains(d['kod'])).where((d) {
            final yy = d['yariyil'] as int?;
            return switch (_filtre) {
              'Önerilen' => sonNot[d['kod']] == 'Başarısız' || yy == null || (yy <= sonraki && yy % 2 == sonraki % 2),
              'Zorunlu' => d['tur'] == 'zorunlu',
              _ => true,
            };
          }).toList()
            // Önce başarısız (tekrar alınması gereken) dersler, sonra zorunlular, sonra yarıyıl sırası
            ..sort((a, b) {
              int oncelik(Map d) => (sonNot[d['kod']] == 'Başarısız' ? 0 : 2) + (d['tur'] == 'zorunlu' ? 0 : 1);
              final o = oncelik(a).compareTo(oncelik(b));
              return o != 0 ? o : ((a['yariyil'] as int?) ?? 99).compareTo((b['yariyil'] as int?) ?? 99);
            });
          final akts = mufredat.where((d) => _secili.contains(d['kod'])).fold<num>(0, (t, d) => t + d['akts']);

          return Column(children: [
            Container(
              color: Colors.white,
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('$sonraki. yarıyıl ($donem) için ders seçin',
                    style: const TextStyle(fontWeight: FontWeight.w700, color: Renk.ana)),
                const SizedBox(height: 8),
                Wrap(spacing: 8, children: [
                  for (final f in ['Önerilen', 'Zorunlu', 'Tümü'])
                    ChoiceChip(
                        label: Text(f), selected: _filtre == f, onSelected: (_) => setState(() => _filtre = f)),
                ]),
              ]),
            ),
            Expanded(
              child: ListView(padding: const EdgeInsets.only(bottom: 16), children: [
                if (_sonuc != null) _SonucKarti(sonuc: _sonuc!),
                for (final d in adaylar)
                  CheckboxListTile(
                    value: _secili.contains(d['kod']),
                    onChanged: (s) => setState(() {
                      s == true ? _secili.add(d['kod']) : _secili.remove(d['kod']);
                      _sonuc = null;
                    }),
                    title: Text('${d['kod']}  ${d['ad']}'),
                    subtitle: Text([
                      '${d['akts']} AKTS',
                      d['yariyil'] != null ? '${d['yariyil']}. yarıyıl' : 'seçmeli (B)',
                      if (sonNot[d['kod']] == 'Başarısız') 'daha önce başarısız',
                      if ((d['on_kosul'] as List?)?.isNotEmpty ?? false) 'ön koşul: ${(d['on_kosul'] as List).join(', ')}',
                    ].join(' · ')),
                    secondary: sonNot[d['kod']] == 'Başarısız'
                        ? const Icon(Icons.replay, color: Renk.basarisiz)
                        : Icon(d['tur'] == 'zorunlu' ? Icons.book_outlined : Icons.bookmark_border),
                  ),
              ]),
            ),
            SafeArea(
              top: false,
              child: Container(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 10),
                decoration: BoxDecoration(color: Colors.white, boxShadow: [
                  BoxShadow(color: Colors.black.withValues(alpha: 0.06), blurRadius: 8, offset: const Offset(0, -2)),
                ]),
                child: Row(children: [
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min,
                        children: [
                          Text('${_secili.length} ders · $akts AKTS',
                              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                          const Text('Dönemlik sınır genellikle 30–40 AKTS',
                              style: TextStyle(fontSize: 12, color: Colors.black54)),
                        ]),
                  ),
                  FilledButton.icon(
                    onPressed: _secili.isEmpty || _kontrolEdiliyor ? null : _kontrolEt,
                    icon: _kontrolEdiliyor
                        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.fact_check_outlined),
                    label: const Text('Planı kontrol et'),
                  ),
                ]),
              ),
            ),
          ]);
        },
      );
}

class _SonucKarti extends StatelessWidget {
  const _SonucKarti({required this.sonuc});
  final Map<String, dynamic> sonuc;

  @override
  Widget build(BuildContext context) {
    if (sonuc.containsKey('hata')) {
      return Card(child: ListTile(leading: const Icon(Icons.error_outline), title: Text('${sonuc['hata']}')));
    }
    final uygun = sonuc['uygun'] == true;
    final renk = uygun ? Renk.basarili : Renk.basarisiz;
    final sorunlar = (sonuc['sorunlar'] as List?) ?? [];
    final uyarilar = (sonuc['uyarilar'] as List?) ?? [];
    return Card(
      color: renk.withValues(alpha: 0.07),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(uygun ? Icons.check_circle : Icons.cancel, color: renk),
            const SizedBox(width: 10),
            Expanded(
              child: Text(uygun ? 'Plan yönetmeliğe uygun' : 'Plan yönetmeliğe uygun değil',
                  style: TextStyle(fontWeight: FontWeight.w700, color: renk, fontSize: 16)),
            ),
            Text('${sonuc['toplam_akts']} / ${sonuc['ust_sinir_akts']} AKTS'),
          ]),
          for (final s in sorunlar) _Madde(metin: '$s', ikon: Icons.close, renk: Renk.basarisiz),
          for (final u in uyarilar) _Madde(metin: '$u', ikon: Icons.warning_amber, renk: Renk.kosullu),
          const SizedBox(height: 6),
          Text('Kaynak: ${sonuc['kaynak'] ?? ''}', style: const TextStyle(fontSize: 11, color: Colors.black54)),
        ]),
      ),
    );
  }
}

class _Madde extends StatelessWidget {
  const _Madde({required this.metin, required this.ikon, required this.renk});
  final String metin;
  final IconData ikon;
  final Color renk;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 8),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(ikon, size: 18, color: renk),
          const SizedBox(width: 8),
          Expanded(child: Text(metin)),
        ]),
      );
}
