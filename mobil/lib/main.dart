import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:material_ui/material_ui.dart';

import 'api.dart';

void main() => runApp(const Uygulama());

// Tarayıcıda sunucu aynı bilgisayardadır; Android emülatöründe bilgisayar 10.0.2.2 adresindedir.
final api = Api(kIsWeb ? 'http://localhost:8000' : 'http://10.0.2.2:8000');

class Uygulama extends StatelessWidget {
  const Uygulama({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Mezuniyet Asistanı',
        theme: ThemeData(colorSchemeSeed: const Color(0xFF2A6F97), useMaterial3: true),
        home: const OgrenciSecimi(),
      );
}

/// 1. ekran: sentetik öğrenci listesi ve özet durum.
class OgrenciSecimi extends StatefulWidget {
  const OgrenciSecimi({super.key});
  @override
  State<OgrenciSecimi> createState() => _OgrenciSecimiState();
}

class _OgrenciSecimiState extends State<OgrenciSecimi> {
  late Future<List<dynamic>> _liste = api.ogrenciler();

  Future<void> _adresDegistir() async {
    final c = TextEditingController(text: api.tabanAdres);
    final yeni = await showDialog<String>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Sunucu adresi'),
        content: TextField(controller: c),
        actions: [TextButton(onPressed: () => Navigator.pop(context, c.text), child: const Text('Kaydet'))],
      ),
    );
    if (yeni != null && yeni.isNotEmpty) setState(() { api.tabanAdres = yeni; _liste = api.ogrenciler(); });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Öğrenci seç'), actions: [
          IconButton(icon: const Icon(Icons.settings), onPressed: _adresDegistir),
        ]),
        body: FutureBuilder<List<dynamic>>(
          future: _liste,
          builder: (context, s) {
            if (s.hasError) return Center(child: Text('Bağlanılamadı: ${s.error}'));
            if (!s.hasData) return const Center(child: CircularProgressIndicator());
            return ListView(
              children: [
                for (final o in s.data!)
                  ListTile(
                    leading: Icon(o['mezun_olabilir'] == true ? Icons.school : Icons.person,
                        color: o['mezun_olabilir'] == true ? Colors.green : null),
                    title: Text('${o['ogrenci_id']} · GANO ${o['gano'] ?? '-'}'),
                    subtitle: Text('${o['tamamlanan_yariyil']}. yarıyıl · kalan ${o['kalan_akts']} AKTS'),
                    onTap: () => Navigator.push(context,
                        MaterialPageRoute(builder: (_) => Sohbet(ogrenciId: o['ogrenci_id']))),
                  ),
              ],
            );
          },
        ),
      );
}

/// Modelin bazen eklediği Markdown işaretlerini (**, #, madde imi) ekranda göstermemek için temizler.
String _duzMetin(String s) => s
    .replaceAll(RegExp(r'\*\*|__'), '')
    .replaceAll(RegExp(r'^#+\s*', multiLine: true), '')
    .replaceAll(RegExp(r'^\s*[-*]\s+', multiLine: true), '• ');

/// 2. ekran: soru-cevap; cevabın dayandığı araç ve yönetmelik maddeleri gösterilir.
class Sohbet extends StatefulWidget {
  const Sohbet({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<Sohbet> createState() => _SohbetState();
}

class _SohbetState extends State<Sohbet> {
  final _soru = TextEditingController();
  final _mesajlar = <Map<String, dynamic>>[];
  String _model = 'lfm3:1.7b';
  bool _bekliyor = false;

  Future<void> _gonder() async {
    final soru = _soru.text.trim();
    if (soru.isEmpty || _bekliyor) return;
    setState(() { _mesajlar.add({'kim': 'ogrenci', 'metin': soru}); _bekliyor = true; _soru.clear(); });
    try {
      final c = await api.sor(widget.ogrenciId, soru, _model);
      _mesajlar.add({'kim': 'asistan', ...c});
    } catch (e) {
      _mesajlar.add({'kim': 'hata', 'metin': '$e'});
    }
    setState(() => _bekliyor = false);
  }

  Widget _balon(Map<String, dynamic> m) {
    if (m['kim'] == 'ogrenci') {
      return Align(alignment: Alignment.centerRight, child: Card(
          color: Theme.of(context).colorScheme.primaryContainer,
          child: Padding(padding: const EdgeInsets.all(12), child: Text(m['metin']))));
    }
    if (m['kim'] == 'hata') return Card(color: Colors.red.shade50, child: ListTile(title: Text(m['metin'])));
    final maddeler = (m['ilgili_maddeler'] as List?) ?? [];
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(_duzMetin(m['cevap'] ?? '')),
          const SizedBox(height: 8),
          Text('${m['model']} · araç: ${m['arac']} · ${m['sure_sn']?.toStringAsFixed(1)} sn',
              style: Theme.of(context).textTheme.bodySmall),
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            title: const Text('Dayanak maddeler'),
            children: [for (final p in maddeler) ListTile(dense: true,
                title: Text('${p['belge']} Madde ${p['madde']}'), subtitle: Text(p['baslik'] ?? ''))],
          ),
          Text(m['uyari'] ?? '', style: Theme.of(context).textTheme.labelSmall),
        ]),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(widget.ogrenciId), actions: [
          DropdownButton<String>(
            value: _model,
            items: const [
              DropdownMenuItem(value: 'lfm3:1.7b', child: Text('LFM3')),
              DropdownMenuItem(value: 'qwen2.5:1.5b', child: Text('Qwen2.5')),
              DropdownMenuItem(value: 'gemma3:1b', child: Text('Gemma 3')),
            ],
            onChanged: (v) => setState(() => _model = v!),
          ),
        ]),
        body: Column(children: [
          Expanded(child: ListView(padding: const EdgeInsets.all(8), children: _mesajlar.map(_balon).toList())),
          if (_bekliyor) const LinearProgressIndicator(),
          SafeArea(
            child: Row(children: [
              Expanded(child: Padding(padding: const EdgeInsets.all(8), child: TextField(
                  controller: _soru, onSubmitted: (_) => _gonder(),
                  decoration: const InputDecoration(hintText: 'Örn: Mezun olabilir miyim?')))),
              IconButton(icon: const Icon(Icons.send), onPressed: _gonder),
            ]),
          ),
        ]),
      );
}
