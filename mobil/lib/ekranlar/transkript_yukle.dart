import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

/// Yeni (sentetik) öğrenci ekleme (TÜBİTAK formu 2.6).
/// * Hazır örnek öğrenciler: tek dokunuşla yüklenir ve öğrenci sayfası açılır (tanıtım için).
/// * Kendi transkripti: JSON metni yapıştırılır.
///   Biçim: {"tamamlanan_yariyil": 2, "dersler": [{"kod","yariyil","donem","harf"}, ...]}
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

const _ikonlar = {
  'school': Icons.school_outlined,
  'replay': Icons.replay,
  'trending_down': Icons.trending_down,
  'flag': Icons.flag_outlined,
  'verified': Icons.verified_outlined,
};

class _TranskriptYukleState extends State<TranskriptYukle> {
  final _metin = TextEditingController();
  late final Future<List<dynamic>> _ornekler = api.ornekTranskriptler();
  String? _hata;
  String? _yuklenen; // yüklenmekte olan örneğin id'si ya da 'json'

  Future<void> _gonder(Map<String, dynamic> veri, String kim) async {
    setState(() {
      _hata = null;
      _yuklenen = kim;
    });
    try {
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
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('Yeni öğrenci ${sonuc['ogrenci_id']} numarasıyla eklendi')));
        Navigator.pop(context, sonuc['ogrenci_id'] as String);
      }
    } catch (e) {
      setState(() => _hata = '$e');
    }
    if (mounted) setState(() => _yuklenen = null);
  }

  void _jsonYukle() {
    try {
      _gonder(jsonDecode(_metin.text) as Map<String, dynamic>, 'json');
    } on FormatException {
      setState(() => _hata = 'Metin geçerli bir JSON değil. Örnek şablonu inceleyin.');
    } catch (_) {
      setState(() => _hata = 'Beklenen biçim: {"tamamlanan_yariyil": 2, "dersler": [...]}');
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Yeni öğrenci ekle', style: TextStyle(fontWeight: FontWeight.w700)),
            Text('Sentetik transkript yükle', style: TextStyle(fontSize: 12, color: Colors.white70)),
          ]),
        ),
        body: ListView(padding: const EdgeInsets.fromLTRB(16, 16, 16, 32), children: [
          const Row(children: [
            Icon(Icons.bolt, color: Renk.ana),
            SizedBox(width: 8),
            Text('Hazır örnek öğrenciler',
                style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: Renk.ana)),
          ]),
          const Padding(
            padding: EdgeInsets.fromLTRB(0, 4, 0, 10),
            child: Text('Birine dokunun: transkript yüklenir, öğrenciye yeni numara verilir ve sayfası açılır.',
                style: TextStyle(fontSize: 12.5, color: Colors.black54)),
          ),
          FutureBuilder<List<dynamic>>(
            future: _ornekler,
            builder: (context, d) {
              if (d.hasError) return HataKutusu(mesaj: '${d.error}');
              if (!d.hasData) {
                return const Padding(padding: EdgeInsets.all(24), child: Center(child: CircularProgressIndicator()));
              }
              return Column(children: [
                for (final o in d.data!.cast<Map<String, dynamic>>())
                  _OrnekKarti(
                    o: o,
                    yukleniyor: _yuklenen == o['id'],
                    pasif: _yuklenen != null,
                    sec: () => _gonder({...o, 'aciklama': o['baslik']}, o['id']),
                  ),
              ]);
            },
          ),
          if (_hata != null)
            Container(
              margin: const EdgeInsets.only(top: 8),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                  color: Renk.basarisiz.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(12)),
              child: Text(_hata!, style: const TextStyle(color: Renk.basarisiz)),
            ),
          const SizedBox(height: 12),
          Card(
            margin: EdgeInsets.zero,
            clipBehavior: Clip.antiAlias,
            child: ExpansionTile(
              shape: const Border(),
              collapsedShape: const Border(),
              leading: const Icon(Icons.data_object, color: Renk.ana),
              title: const Text('Kendi transkriptini yapıştır (JSON)', style: TextStyle(fontWeight: FontWeight.w700)),
              subtitle: const Text('Ders kodu, yarıyıl, dönem ve harf notu', style: TextStyle(fontSize: 12)),
              childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
              children: [
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton.icon(
                    onPressed: () => setState(() => _metin.text = _ornek),
                    icon: const Icon(Icons.auto_fix_high),
                    label: const Text('Örnek şablon'),
                  ),
                ),
                TextField(
                  controller: _metin,
                  minLines: 8,
                  maxLines: 16,
                  style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
                  decoration: InputDecoration(
                    hintText: '{"tamamlanan_yariyil": 2, "dersler": [...]}',
                    fillColor: Renk.zemin,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
                  ),
                ),
                const SizedBox(height: 12),
                FilledButton.icon(
                  onPressed: _yuklenen != null ? null : _jsonYukle,
                  icon: _yuklenen == 'json'
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.cloud_upload_outlined),
                  label: const Text('Yükle ve değerlendir'),
                  style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(50)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          const Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.privacy_tip_outlined, color: Colors.black45, size: 18),
            SizedBox(width: 8),
            Expanded(
              child: Text(
                'Yalnızca sentetik (uydurma) transkript yükleyin; gerçek öğrenci bilgisi yüklemeyin (KVKK). '
                'Ders kodları müfredatta olmalı, harf notları AA–FF arasında olmalıdır.',
                style: TextStyle(fontSize: 12, color: Colors.black54),
              ),
            ),
          ]),
        ]),
      );
}

class _OrnekKarti extends StatelessWidget {
  const _OrnekKarti({required this.o, required this.yukleniyor, required this.pasif, required this.sec});
  final Map<String, dynamic> o;
  final bool yukleniyor, pasif;
  final VoidCallback sec;

  @override
  Widget build(BuildContext context) {
    final mezun = o['mezun_olabilir'] == true;
    final gano = o['gano'] as num?;
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: pasif ? null : sec,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(
              width: 46,
              height: 46,
              decoration: BoxDecoration(color: Renk.ana.withValues(alpha: 0.09), borderRadius: BorderRadius.circular(14)),
              child: Icon(_ikonlar[o['ikon']] ?? Icons.person_outline, color: Renk.ana),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${o['baslik']}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                const SizedBox(height: 3),
                Text('${o['aciklama']}', style: const TextStyle(fontSize: 12.5, color: Colors.black54, height: 1.3)),
                const SizedBox(height: 8),
                Wrap(spacing: 6, runSpacing: 4, children: [
                  Etiket('${o['tamamlanan_yariyil']}. yarıyıl', renk: Colors.blueGrey),
                  Etiket('GANO ${sayi(gano)}', renk: Renk.ganoRengi(gano)),
                  Etiket('${o['tamamlanan_akts']}/240 AKTS', renk: Renk.ana),
                  if (mezun) const Etiket('Mezun olabilir', renk: Renk.basarili, ikon: Icons.school),
                ]),
              ]),
            ),
            const SizedBox(width: 8),
            yukleniyor
                ? const Padding(
                    padding: EdgeInsets.only(top: 12),
                    child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)),
                  )
                : const Padding(padding: EdgeInsets.only(top: 10), child: Icon(Icons.add_circle, color: Renk.ana)),
          ]),
        ),
      ),
    );
  }
}
