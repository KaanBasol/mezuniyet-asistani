import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../tema.dart';

/// Sentetik transkript yükleme (TÜBİTAK formu 2.6). JSON metni yapıştırılır veya örnek şablon kullanılır.
/// Kabul edilen biçim: {"tamamlanan_yariyil": 2, "dersler": [{"kod","yariyil","donem","harf"}, ...]}
/// data/transcripts/S001.json gibi tam transkript dosyaları da doğrudan yapıştırılabilir.
class TranskriptYukle extends StatefulWidget {
  const TranskriptYukle({super.key});
  @override
  State<TranskriptYukle> createState() => _TranskriptYukleState();
}

const _ornek = '''{
  "aciklama": "1. sınıf örnek öğrenci",
  "tamamlanan_yariyil": 2,
  "dersler": [
    {"kod": "BSM101", "yariyil": 1, "donem": "guz", "harf": "BA"},
    {"kod": "MAT195", "yariyil": 1, "donem": "guz", "harf": "FF"},
    {"kod": "FIZ195", "yariyil": 1, "donem": "guz", "harf": "CC"},
    {"kod": "BSM104", "yariyil": 2, "donem": "bahar", "harf": "AA"},
    {"kod": "MAT198", "yariyil": 2, "donem": "bahar", "harf": "DC"}
  ]
}''';

class _TranskriptYukleState extends State<TranskriptYukle> {
  final _metin = TextEditingController();
  String? _hata;
  bool _gonderiliyor = false;

  Future<void> _yukle() async {
    setState(() {
      _hata = null;
      _gonderiliyor = true;
    });
    try {
      final veri = jsonDecode(_metin.text) as Map<String, dynamic>;
      final dersler = (veri['dersler'] as List)
          .map((d) => {'kod': d['kod'], 'yariyil': d['yariyil'], 'donem': d['donem'], 'harf': d['harf']})
          .toList();
      final sonuc = await api.transkriptYukle({
        'tamamlanan_yariyil': veri['tamamlanan_yariyil'] ??
            dersler.map((d) => d['yariyil'] as int).fold<int>(0, (a, b) => a > b ? a : b),
        'aciklama': veri['aciklama'] ?? 'Yüklenen transkript',
        'dersler': dersler,
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('${sonuc['ogrenci_id']} numarasıyla kaydedildi')));
        Navigator.pop(context, sonuc['ogrenci_id'] as String);
      }
    } on FormatException {
      setState(() => _hata = 'Metin geçerli bir JSON değil. Örnek şablonu inceleyin.');
    } catch (e) {
      setState(() => _hata = '$e');
    }
    if (mounted) setState(() => _gonderiliyor = false);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Transkript yükle')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Card(
            margin: EdgeInsets.zero,
            child: Padding(
              padding: EdgeInsets.all(14),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.privacy_tip_outlined, color: Renk.ana),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Yalnızca sentetik (uydurma) transkript yükleyin; gerçek öğrenci bilgisi yüklemeyin (KVKK). '
                    'Ders kodları müfredatta olmalı, harf notları AA–FF arasında olmalıdır.',
                    style: TextStyle(fontSize: 13),
                  ),
                ),
              ]),
            ),
          ),
          const SizedBox(height: 16),
          Row(children: [
            const Text('Transkript (JSON)', style: TextStyle(fontWeight: FontWeight.w700)),
            const Spacer(),
            TextButton.icon(
              onPressed: () => setState(() => _metin.text = _ornek),
              icon: const Icon(Icons.auto_fix_high),
              label: const Text('Örnek şablon'),
            ),
          ]),
          TextField(
            controller: _metin,
            minLines: 12,
            maxLines: 20,
            style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
            decoration: InputDecoration(
              hintText: '{"tamamlanan_yariyil": 2, "dersler": [...]}',
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
            ),
          ),
          if (_hata != null)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(_hata!, style: const TextStyle(color: Renk.basarisiz)),
            ),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: _gonderiliyor ? null : _yukle,
            icon: const Icon(Icons.cloud_upload_outlined),
            label: const Text('Yükle ve değerlendir'),
            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          ),
        ]),
      );
}
