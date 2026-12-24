import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';
import 'asistan.dart' show beklenenAraclar, hazirSorular, modelAdlari;
import 'cevap_karti.dart';

/// Her modelin karşılaştırmadaki rengi
const modelRenkleri = {
  'lfm3:1.7b': Color(0xFF00897B),
  'qwen2.5:1.5b': Color(0xFF6A1B9A),
  'gemma3:1b': Color(0xFFE65100),
};

/// Model karşılaştırma: aynı soru üç modele sorulur, cevaplar yan yana (alt alta) gösterilir.
/// Hazır sorularda Python araçlarının hesapladığı doğru cevap da üstte verilir.
class KarsilastirSekmesi extends StatefulWidget {
  const KarsilastirSekmesi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<KarsilastirSekmesi> createState() => _KarsilastirSekmesiState();
}

class _Tur {
  _Tur(this.soru);
  final String soru;
  Map<String, dynamic>? dogru; // Python araçlarının sonucu (yalnızca hazır sorularda)
  final cevaplar = <String, Map<String, dynamic>>{}; // model -> /sor cevabı ya da {'hata': ...}
  String? calisan; // şu an cevaplayan model
}

class _KarsilastirSekmesiState extends State<KarsilastirSekmesi> {
  final _soru = TextEditingController();
  final _turlar = <_Tur>[]; // en yenisi en üstte
  bool _calisiyor = false;

  Future<void> _sor([String? hazir]) async {
    final soru = (hazir ?? _soru.text).trim();
    if (soru.isEmpty || _calisiyor) return;
    final tur = _Tur(soru);
    setState(() {
      _turlar.insert(0, tur);
      _calisiyor = true;
      _soru.clear();
    });
    if (beklenenAraclar.containsKey(soru)) {
      try {
        final r = await Future.wait([api.mezuniyet(widget.ogrenciId), api.basarisiz(widget.ogrenciId)]);
        tur.dogru = {'mezuniyet': r[0], 'basarisiz': r[1]};
      } catch (_) {}
      if (mounted) setState(() {});
    }
    // Modeller sırayla çalıştırılır: 4 GB ekran kartında aynı anda üç model ısınmaya ve yavaşlamaya yol açar
    for (final model in modelAdlari.keys) {
      if (!mounted) return;
      setState(() => tur.calisan = model);
      try {
        tur.cevaplar[model] = await api.sor(widget.ogrenciId, soru, model);
      } catch (e) {
        tur.cevaplar[model] = {'hata': '$e'};
      }
    }
    if (!mounted) return;
    setState(() {
      tur.calisan = null;
      _calisiyor = false;
    });
  }

  @override
  void dispose() {
    _soru.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Column(children: [
        Container(
          decoration: BoxDecoration(color: Colors.white, boxShadow: [
            BoxShadow(color: Colors.black.withValues(alpha: 0.05), blurRadius: 6, offset: const Offset(0, 2)),
          ]),
          padding: const EdgeInsets.only(top: 10, bottom: 10),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 16),
              child: Row(children: [
                Icon(Icons.compare_arrows, color: Renk.ana, size: 18),
                SizedBox(width: 8),
                Text('Aynı soruyu üç modele sor',
                    style: TextStyle(fontWeight: FontWeight.w700, color: Renk.ana, fontSize: 14)),
              ]),
            ),
            const SizedBox(height: 8),
            // Hazır sorular tek satırda yana kayar; ekranın büyük kısmı cevaplara kalır
            SizedBox(
              height: 36,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 12),
                children: [
                  for (final s in hazirSorular)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ActionChip(
                        backgroundColor: Renk.ana.withValues(alpha: 0.08),
                        avatar: const Icon(Icons.bolt, size: 16, color: Renk.ana),
                        label: Text(s, style: const TextStyle(fontSize: 12.5, color: Renk.ana)),
                        onPressed: _calisiyor ? null : () => _sor(s),
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 8),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: Row(children: [
                Expanded(
                  child: TextField(
                    controller: _soru,
                    onSubmitted: (_) => _sor(),
                    textInputAction: TextInputAction.send,
                    decoration: InputDecoration(
                      hintText: 'Kendi sorunuzu yazın…',
                      fillColor: Renk.zemin,
                      isDense: true,
                      border:
                          OutlineInputBorder(borderRadius: BorderRadius.circular(28), borderSide: BorderSide.none),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filled(
                    onPressed: _calisiyor ? null : _sor, icon: const Icon(Icons.send), tooltip: 'Üç modele sor'),
              ]),
            ),
          ]),
        ),
        Expanded(
          child: _turlar.isEmpty
              ? const _Bos()
              : ListView(
                  padding: const EdgeInsets.only(bottom: 24),
                  children: [for (final t in _turlar) _TurGorunumu(t: t)],
                ),
        ),
      ]);
}

class _Bos extends StatelessWidget {
  const _Bos();
  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(28), children: [
        const Icon(Icons.leaderboard_outlined, size: 56, color: Renk.ana),
        const SizedBox(height: 12),
        const Text('Modelleri karşılaştırın',
            textAlign: TextAlign.center, style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        const Text(
          'Yukarıdan bir soru seçin. LFM3, Qwen2.5 ve Gemma 3 aynı soruyu aynı yönetmelik maddeleri ve '
          'araçlarla sırayla cevaplar. Hazır sorularda Python araçlarının hesapladığı doğru cevap da gösterilir.',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.black54),
        ),
        const SizedBox(height: 20),
        Wrap(alignment: WrapAlignment.center, spacing: 8, runSpacing: 8, children: [
          for (final e in modelAdlari.entries) _ModelRozeti(model: e.key),
        ]),
      ]);
}

class _TurGorunumu extends StatelessWidget {
  const _TurGorunumu({required this.t});
  final _Tur t;

  @override
  Widget build(BuildContext context) {
    final beklenen = beklenenAraclar[t.soru];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 6),
        child: Row(children: [
          const Icon(Icons.help_outline, size: 18, color: Renk.ana),
          const SizedBox(width: 8),
          Expanded(
            child: Text('"${t.soru}"',
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15.5, color: Renk.ana)),
          ),
        ]),
      ),
      _Skorlar(t: t, beklenen: beklenen),
      if (beklenen != null)
        const Padding(
          padding: EdgeInsets.fromLTRB(20, 2, 20, 4),
          child: Text('Araç: model doğru hesaplama aracını seçti mi? · Sonuç: cevaptaki karar/sayı Python '
              'sonucuyla aynı mı? (otomatik kontrol)',
              style: TextStyle(fontSize: 11, color: Colors.black45)),
        ),
      if (t.dogru != null) _DogruCevap(soru: t.soru, veri: t.dogru!),
      for (final model in modelAdlari.keys) _ModelBolumu(t: t, model: model, beklenen: beklenen),
      const Divider(height: 32, indent: 16, endIndent: 16),
    ]);
  }
}

/// Üst şerit: her modelin süresi ve (hazır sorularda) doğru aracı seçip seçmediği
class _Skorlar extends StatelessWidget {
  const _Skorlar({required this.t, required this.beklenen});
  final _Tur t;
  final String? beklenen;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12),
        child: Row(children: [
          for (final model in modelAdlari.keys)
            Expanded(
              child: Container(
                margin: const EdgeInsets.all(4),
                padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 6),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: modelRenkleri[model]!.withValues(alpha: 0.35)),
                ),
                child: Column(children: [
                  Text(modelAdlari[model]!,
                      style: TextStyle(fontWeight: FontWeight.w700, color: modelRenkleri[model], fontSize: 13)),
                  const SizedBox(height: 6),
                  _skorIcerik(model),
                ]),
              ),
            ),
        ]),
      );

  Widget _skorIcerik(String model) {
    final c = t.cevaplar[model];
    if (c == null) {
      return SizedBox(
        height: 52,
        child: Center(
          child: t.calisan == model
              ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
              : const Text('sırada', style: TextStyle(fontSize: 12, color: Colors.black45)),
        ),
      );
    }
    if (c.containsKey('hata')) {
      return const SizedBox(height: 52, child: Icon(Icons.error_outline, color: Renk.basarisiz));
    }
    final kontrol = c['kontrol'] as Map?;
    final aracDogru = beklenen != null
        ? c['arac'] == beklenen && c['arac_basarili'] != false && c['duzeltilen_arac'] == null
        : c['arac_basarili'] != false && c['arac'] != null && c['arac'] != 'yok';
    return SizedBox(
      height: 52,
      child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
        _SkorSatiri(ad: 'Araç', dogru: aracDogru),
        if (kontrol != null) _SkorSatiri(ad: 'Sonuç', dogru: kontrol['dogru'] == true),
        Text('${sayi(c['sure_sn'] as num?, 1)} sn', style: const TextStyle(fontSize: 11.5, color: Colors.black54)),
      ]),
    );
  }
}

class _SkorSatiri extends StatelessWidget {
  const _SkorSatiri({required this.ad, required this.dogru});
  final String ad;
  final bool dogru;
  @override
  Widget build(BuildContext context) => Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        Icon(dogru ? Icons.check_circle : Icons.cancel, size: 14, color: dogru ? Renk.basarili : Renk.basarisiz),
        const SizedBox(width: 3),
        Text(ad, style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: dogru ? Renk.basarili : Renk.basarisiz)),
      ]);
}

/// Python araçlarının hesapladığı kesin sonuç (modellerin cevabıyla karşılaştırmak için)
class _DogruCevap extends StatelessWidget {
  const _DogruCevap({required this.soru, required this.veri});
  final String soru;
  final Map<String, dynamic> veri;

  @override
  Widget build(BuildContext context) {
    final mez = veri['mezuniyet'] as Map<String, dynamic>;
    final bas = veri['basarisiz'] as Map<String, dynamic>;
    final kalanlar = (bas['basarisiz_dersler'] as List?) ?? [];
    final metin = switch (soru) {
      'Mezun olabilir miyim?' => mez['mezun_olabilir'] == true
          ? 'Evet, mezun olabilir.'
          : 'Hayır, mezun olamaz. ${((mez['nedenler'] as List?) ?? []).join(' ')}',
      'Genel not ortalamam kaç?' => 'GANO: ${sayi(mez['gano'] as num?)}',
      'Hangi derslerden kaldım?' => kalanlar.isEmpty
          ? 'Başarısız dersi yok.'
          : kalanlar.map((d) => '${d['kod']} ${d['ad']} (${d['harf']})').join(', '),
      'Mezuniyete kaç AKTS kaldı?' =>
        '${mez['tamamlanan_akts']} AKTS tamamlandı, ${mez['kalan_akts']} AKTS kaldı (gereken 240).',
      _ => '',
    };
    return Card(
      color: Renk.basarili.withValues(alpha: 0.07),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Icon(Icons.verified_outlined, color: Renk.basarili),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Doğru cevap (Python araçlarıyla hesaplandı)',
                  style: TextStyle(fontWeight: FontWeight.w700, color: Renk.basarili, fontSize: 13)),
              const SizedBox(height: 4),
              Text(metin, style: const TextStyle(height: 1.35)),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _ModelBolumu extends StatelessWidget {
  const _ModelBolumu({required this.t, required this.model, required this.beklenen});
  final _Tur t;
  final String model;
  final String? beklenen;

  @override
  Widget build(BuildContext context) {
    final c = t.cevaplar[model];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 2),
        child: Row(children: [
          _ModelRozeti(model: model),
          const SizedBox(width: 8),
          if (c == null && t.calisan == model)
            const Expanded(
              child: Text('cevaplıyor: yönetmelik aranıyor, hesaplama yapılıyor…',
                  style: TextStyle(fontSize: 12, color: Colors.black54)),
            )
          else if (c == null)
            const Text('sırada bekliyor', style: TextStyle(fontSize: 12, color: Colors.black45)),
        ]),
      ),
      if (c != null && c.containsKey('hata'))
        Card(
          color: Colors.red.shade50,
          child: ListTile(leading: const Icon(Icons.error_outline, color: Renk.basarisiz), title: Text('${c['hata']}')),
        )
      else if (c != null)
        CevapKarti(m: c, beklenenArac: beklenen),
    ]);
  }
}

class _ModelRozeti extends StatelessWidget {
  const _ModelRozeti({required this.model});
  final String model;
  @override
  Widget build(BuildContext context) {
    final renk = modelRenkleri[model]!;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
      decoration: BoxDecoration(color: renk, borderRadius: BorderRadius.circular(20)),
      child: Text(modelAdlari[model]!,
          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 12.5)),
    );
  }
}
