import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

const _modeller = {'lfm3:1.7b': 'LFM3', 'qwen2.5:1.5b': 'Qwen2.5', 'gemma3:1b': 'Gemma 3'};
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
  String _model = 'lfm3:1.7b';

  // Her modelin kendi sohbet sayfası: geçmişi, bekleme durumu ve kaydırma konumu ayrı tutulur.
  final _sohbetler = {for (final m in _modeller.keys) m: <Map<String, dynamic>>[]};
  final _bekleyen = <String>{};
  final _kaydiricilar = {for (final m in _modeller.keys) m: ScrollController()};

  List<Map<String, dynamic>> get _mesajlar => _sohbetler[_model]!;

  Future<void> _gonder([String? hazir]) async {
    final model = _model; // cevap gelene kadar başka modele geçilse de cevap doğru sayfaya yazılır
    final soru = (hazir ?? _soru.text).trim();
    if (soru.isEmpty || _bekleyen.contains(model)) return;
    setState(() {
      _sohbetler[model]!.add({'kim': 'ogrenci', 'metin': soru});
      _bekleyen.add(model);
      _soru.clear();
    });
    _asagi(model);
    try {
      final c = await api.sor(widget.ogrenciId, soru, model);
      _sohbetler[model]!.add({'kim': 'asistan', ...c});
    } catch (e) {
      _sohbetler[model]!.add({'kim': 'hata', 'metin': '$e'});
    }
    if (!mounted) return;
    setState(() => _bekleyen.remove(model));
    _asagi(model);
  }

  void _asagi(String model) => WidgetsBinding.instance.addPostFrameCallback((_) {
        final k = _kaydiricilar[model]!;
        if (k.hasClients) {
          k.animateTo(k.position.maxScrollExtent, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
        }
      });

  @override
  void dispose() {
    _soru.dispose();
    for (final k in _kaydiricilar.values) {
      k.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final bekliyor = _bekleyen.contains(_model);
    return Column(children: [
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
                  ButtonSegment(
                    value: e.key,
                    label: Text(_sekmeAdi(e.key, e.value), style: const TextStyle(fontSize: 12)),
                  ),
              ],
              selected: {_model},
              onSelectionChanged: (s) => setState(() => _model = s.first),
            ),
          ),
        ]),
      ),
      Expanded(
        child: _mesajlar.isEmpty
            ? _BosEkran(onSec: _gonder, modelAdi: _modeller[_model]!)
            : ListView(
                key: PageStorageKey(_model),
                controller: _kaydiricilar[_model],
                padding: const EdgeInsets.symmetric(vertical: 8),
                children: [for (final m in _mesajlar) _Balon(m: m)],
              ),
      ),
      if (bekliyor)
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          child: Row(children: [
            const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
            const SizedBox(width: 10),
            Expanded(
              child: Text('${_modeller[_model]} düşünüyor: yönetmelik aranıyor, hesaplama yapılıyor…',
                  style: const TextStyle(color: Colors.black54, fontSize: 13)),
            ),
          ]),
        ),
      // Sohbet başladıktan sonra da hazır sorular tek dokunuşla sorulabilsin
      if (_mesajlar.isNotEmpty)
        SizedBox(
          height: 44,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            children: [
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: ActionChip(
                  avatar: const Icon(Icons.refresh, size: 16),
                  label: const Text('Yeni sohbet', style: TextStyle(fontSize: 12)),
                  tooltip: 'Bu modelin sohbetini temizle',
                  onPressed: bekliyor ? null : () => setState(_mesajlar.clear),
                ),
              ),
              for (final o in _oneriler)
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ActionChip(
                    label: Text(o, style: const TextStyle(fontSize: 12)),
                    onPressed: bekliyor ? null : () => _gonder(o),
                  ),
                ),
            ],
          ),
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
                decoration: InputDecoration(hintText: '${_modeller[_model]} modeline sorun…'),
              ),
            ),
            const SizedBox(width: 8),
            IconButton.filled(
                onPressed: bekliyor ? null : _gonder, icon: const Icon(Icons.send), tooltip: 'Gönder'),
          ]),
        ),
      ),
    ]);
  }

  /// Sekme adında o modelle kaç soru sorulduğunu gösterir: "LFM3 (2)"
  String _sekmeAdi(String model, String ad) {
    final n = _sohbetler[model]!.where((m) => m['kim'] == 'ogrenci').length;
    return n == 0 ? ad : '$ad ($n)';
  }
}

class _BosEkran extends StatelessWidget {
  const _BosEkran({required this.onSec, required this.modelAdi});
  final void Function(String) onSec;
  final String modelAdi;
  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(24), children: [
        const Icon(Icons.forum_outlined, size: 56, color: Renk.ana),
        const SizedBox(height: 12),
        Text('$modelAdi modeline soru sorun',
            textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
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
          if ((m['cevap'] ?? '').toString().isNotEmpty)
            Text(duzMetin(m['cevap']), style: const TextStyle(height: 1.4)),
          if (m['cevap_uyarisi'] != null)
            _UyariSatiri(metin: '${m['cevap_uyarisi']}', ikon: Icons.data_object, renk: Renk.basarisiz),
          if (m['duzeltilen_ogrenci_id'] != null)
            _UyariSatiri(
              metin: 'Model aracı başka bir öğrenci numarasıyla (${m['duzeltilen_ogrenci_id']}) çağırdı; '
                  'gizlilik için ${m['parametreler']?['ogrenci_id'] ?? 'sizin'} numaranızla düzeltildi.',
              ikon: Icons.shield_outlined,
              renk: Renk.kosullu,
            ),
          const SizedBox(height: 10),
          Wrap(spacing: 6, runSpacing: 6, children: [
            Etiket('${m['model']}', renk: Renk.ana, ikon: Icons.memory),
            if (arac == null || arac == 'yok')
              const Etiket('araç çağrılmadı', renk: Renk.kosullu, ikon: Icons.build_outlined)
            else if (m['arac_basarili'] == false)
              Etiket('geçersiz araç: $arac', renk: Renk.basarisiz, ikon: Icons.error_outline)
            else
              Etiket('$arac', renk: Renk.basarili, ikon: Icons.build_outlined),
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

/// Cevabın altında küçük renkli açıklama satırı (biçim hatası, gizlilik düzeltmesi vb.)
class _UyariSatiri extends StatelessWidget {
  const _UyariSatiri({required this.metin, required this.ikon, required this.renk});
  final String metin;
  final IconData ikon;
  final Color renk;

  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(top: 8),
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: renk.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(10)),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(ikon, size: 18, color: renk),
          const SizedBox(width: 8),
          Expanded(child: Text(metin, style: TextStyle(fontSize: 13, color: renk.withValues(alpha: 0.9)))),
        ]),
      );
}
