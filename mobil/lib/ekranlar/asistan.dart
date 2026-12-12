import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

const _modeller = {'lfm3:1.7b': 'LFM3 1.7B', 'qwen2.5:1.5b': 'Qwen2.5 1.5B', 'gemma3:1b': 'Gemma 3 1B'};
const _oneriler = [
  'Mezun olabilir miyim?',
  'Genel not ortalamam kaç?',
  'Hangi derslerden kaldım?',
  'Mezuniyete kaç AKTS kaldı?',
];

/// Asistan: öğrencinin sorusu ajan (RAG + küçük dil modeli + Python aracı) ile cevaplanır.
class AsistanSekmesi extends StatefulWidget {
  const AsistanSekmesi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<AsistanSekmesi> createState() => _AsistanSekmesiState();
}

class _AsistanSekmesiState extends State<AsistanSekmesi> {
  final _soru = TextEditingController();
  final _kaydir = ScrollController();
  final _mesajlar = <Map<String, dynamic>>[];
  String _model = 'lfm3:1.7b';
  bool _bekliyor = false;

  Future<void> _gonder([String? hazir]) async {
    final soru = (hazir ?? _soru.text).trim();
    if (soru.isEmpty || _bekliyor) return;
    setState(() {
      _mesajlar.add({'kim': 'ogrenci', 'metin': soru});
      _bekliyor = true;
      _soru.clear();
    });
    _asagi();
    try {
      final c = await api.sor(widget.ogrenciId, soru, _model);
      _mesajlar.add({'kim': 'asistan', ...c});
    } catch (e) {
      _mesajlar.add({'kim': 'hata', 'metin': '$e'});
    }
    setState(() => _bekliyor = false);
    _asagi();
  }

  void _asagi() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_kaydir.hasClients) {
          _kaydir.animateTo(_kaydir.position.maxScrollExtent,
              duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
        }
      });

  @override
  Widget build(BuildContext context) => Column(children: [
        Container(
          color: Colors.white,
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: Row(children: [
            const Icon(Icons.memory, size: 18, color: Renk.ana),
            const SizedBox(width: 8),
            const Text('Dil modeli:', style: TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(width: 8),
            Expanded(
              child: SegmentedButton<String>(
                showSelectedIcon: false,
                style: const ButtonStyle(visualDensity: VisualDensity.compact),
                segments: [
                  for (final e in _modeller.entries)
                    ButtonSegment(value: e.key, label: Text(e.value, style: const TextStyle(fontSize: 12))),
                ],
                selected: {_model},
                onSelectionChanged: (s) => setState(() => _model = s.first),
              ),
            ),
          ]),
        ),
        Expanded(
          child: _mesajlar.isEmpty
              ? _BosEkran(onSec: _gonder)
              : ListView(
                  controller: _kaydir,
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  children: [for (final m in _mesajlar) _Balon(m: m)],
                ),
        ),
        if (_bekliyor)
          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 16, vertical: 6),
            child: Row(children: [
              SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
              SizedBox(width: 10),
              Text('Yönetmelik aranıyor, hesaplama yapılıyor…', style: TextStyle(color: Colors.black54)),
            ]),
          ),
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
            child: Row(children: [
              Expanded(
                child: TextField(
                  controller: _soru,
                  onSubmitted: (_) => _gonder(),
                  textInputAction: TextInputAction.send,
                  decoration: const InputDecoration(hintText: 'Sorunuzu yazın…'),
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filled(
                  onPressed: _bekliyor ? null : _gonder, icon: const Icon(Icons.send), tooltip: 'Gönder'),
            ]),
          ),
        ),
      ]);
}

class _BosEkran extends StatelessWidget {
  const _BosEkran({required this.onSec});
  final void Function(String) onSec;
  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(24), children: [
        const Icon(Icons.forum_outlined, size: 56, color: Renk.ana),
        const SizedBox(height: 12),
        const Text('Akademik durumunuzla ilgili soru sorun',
            textAlign: TextAlign.center, style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        const Text(
          'Asistan ilgili yönetmelik maddelerini bulur, hesaplamayı Python araçlarıyla yapar ve sonucu açıklar.',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.black54),
        ),
        const SizedBox(height: 20),
        Wrap(
          alignment: WrapAlignment.center,
          spacing: 8,
          runSpacing: 8,
          children: [for (final o in _oneriler) ActionChip(label: Text(o), onPressed: () => onSec(o))],
        ),
      ]);
}

class _Balon extends StatelessWidget {
  const _Balon({required this.m});
  final Map<String, dynamic> m;

  @override
  Widget build(BuildContext context) {
    if (m['kim'] == 'ogrenci') {
      return Align(
        alignment: Alignment.centerRight,
        child: Container(
          margin: const EdgeInsets.fromLTRB(64, 6, 16, 6),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: const BoxDecoration(
            color: Renk.ana,
            borderRadius: BorderRadius.only(
                topLeft: Radius.circular(18), topRight: Radius.circular(18), bottomLeft: Radius.circular(18)),
          ),
          child: Text(m['metin'], style: const TextStyle(color: Colors.white)),
        ),
      );
    }
    if (m['kim'] == 'hata') {
      return Card(
        color: Colors.red.shade50,
        child: ListTile(leading: const Icon(Icons.error_outline, color: Renk.basarisiz), title: Text(m['metin'])),
      );
    }
    final maddeler = (m['ilgili_maddeler'] as List?) ?? [];
    final arac = m['arac'];
    return Card(
      margin: const EdgeInsets.fromLTRB(16, 6, 40, 6),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(duzMetin(m['cevap'] ?? ''), style: const TextStyle(height: 1.4)),
          const SizedBox(height: 10),
          Wrap(spacing: 6, runSpacing: 6, children: [
            Etiket('${m['model']}', renk: Renk.ana, ikon: Icons.memory),
            Etiket(arac == null ? 'araç çağrılmadı' : '$arac',
                renk: arac == null ? Renk.kosullu : Renk.basarili, ikon: Icons.build_outlined),
            Etiket('${sayi(m['sure_sn'] as num?, 1)} sn', renk: Colors.blueGrey, ikon: Icons.timer_outlined),
          ]),
          Theme(
            data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
            child: ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: Text('Dayanak yönetmelik maddeleri (${maddeler.length})',
                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
              children: [
                for (final p in maddeler)
                  ListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    leading: const Icon(Icons.gavel, size: 18),
                    title: Text('${p['belge']} · Madde ${p['madde']}'),
                    subtitle: Text('${p['baslik'] ?? ''}'),
                    onTap: () => showModalBottomSheet(
                      context: context,
                      showDragHandle: true,
                      isScrollControlled: true,
                      builder: (_) => DraggableScrollableSheet(
                        expand: false,
                        initialChildSize: 0.6,
                        builder: (_, c) => ListView(controller: c, padding: const EdgeInsets.all(20), children: [
                          Text('${p['belge']} · Madde ${p['madde']}',
                              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                          const SizedBox(height: 12),
                          Text('${p['metin']}', style: const TextStyle(height: 1.45)),
                        ]),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          Text(m['uyari'] ?? '', style: const TextStyle(fontSize: 11, color: Colors.black45)),
          const SizedBox(height: 8),
        ]),
      ),
    );
  }
}
