import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../tema.dart';
import 'cevap_karti.dart';

const modelAdlari = {'lfm3:1.7b': 'LFM3', 'qwen2.5:1.5b': 'Qwen2.5', 'gemma3:1b': 'Gemma 3'};
const hazirSorular = [
  'Mezun olabilir miyim?',
  'Genel not ortalamam kaç?',
  'Hangi derslerden kaldım?',
  'Mezuniyete kaç AKTS kaldı?',
];

/// Hazır soruların doğru cevabı için çağrılması gereken araç (karşılaştırmada "doğru araç" etiketi)
const beklenenAraclar = {
  'Mezun olabilir miyim?': 'mezuniyet_kontrol',
  'Genel not ortalamam kaç?': 'gno_hesapla',
  'Hangi derslerden kaldım?': 'basarisiz_dersler',
  'Mezuniyete kaç AKTS kaldı?': 'akts_durumu',
};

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
  final _sohbetler = {for (final m in modelAdlari.keys) m: <Map<String, dynamic>>[]};
  final _bekleyen = <String>{};
  final _kaydiricilar = {for (final m in modelAdlari.keys) m: ScrollController()};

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
                for (final e in modelAdlari.entries)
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
            ? _BosEkran(onSec: _gonder, modelAdi: modelAdlari[_model]!)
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
              child: Text('${modelAdlari[_model]} düşünüyor: yönetmelik aranıyor, hesaplama yapılıyor…',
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
              for (final o in hazirSorular)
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
                decoration: InputDecoration(hintText: '${modelAdlari[_model]} modeline sorun…'),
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

  /// Sohbeti olan modelin adının yanına küçük nokta koyar: "LFM3 •" (düğme tek satırda kalsın diye sayı yok)
  String _sekmeAdi(String model, String ad) =>
      _sohbetler[model]!.any((m) => m['kim'] == 'ogrenci') ? '$ad •' : ad;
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
          children: [for (final o in hazirSorular) ActionChip(label: Text(o), onPressed: () => onSec(o))],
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
    return CevapKarti(m: m, margin: const EdgeInsets.fromLTRB(16, 6, 40, 6));
  }
}
