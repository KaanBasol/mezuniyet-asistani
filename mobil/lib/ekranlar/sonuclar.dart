import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';
import 'karsilastir.dart' show modelRenkleri;

const _modelAdlari = {'lfm3:1.7b': 'LFM3', 'qwen2.5:1.5b': 'Qwen2.5', 'gemma3:1b': 'Gemma 3'};

/// Araştırma sonuçları: 450 çalıştırmalık deneyin ve uygulama testinin grafikleri.
/// Sayılar sunucuda doğrudan deney kayıtlarından hesaplanır (experiments/results/rapor.md ile aynı).
class SonuclarSayfasi extends StatefulWidget {
  const SonuclarSayfasi({super.key});
  @override
  State<SonuclarSayfasi> createState() => _SonuclarSayfasiState();
}

class _SonuclarSayfasiState extends State<SonuclarSayfasi> {
  late Future<Map<String, dynamic>> _veri = api.sonuclar();

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Araştırma sonuçları', style: TextStyle(fontWeight: FontWeight.w700)),
            Text('Küçük dil modellerinin karşılaştırılması', style: TextStyle(fontSize: 12, color: Colors.white70)),
          ]),
        ),
        body: Yukleyici<Map<String, dynamic>>(
          gelecek: _veri,
          yenile: () => setState(() => _veri = api.sonuclar()),
          olustur: (o) {
            final deney = o['deney'] as Map<String, dynamic>;
            final genel = (deney['genel'] as List).cast<Map<String, dynamic>>();
            final uyg = o['uygulama'] as Map<String, dynamic>;
            return ListView(padding: const EdgeInsets.only(bottom: 32), children: [
              _Ozet(deney: deney, genel: genel),
              const _Lejant(),
              _Bolum(
                baslik: 'Genel karşılaştırma',
                aciklama: '450 çalıştırmada (her model 150) ölçülen başarı oranları.',
                ikon: Icons.leaderboard_outlined,
                child: Column(children: [
                  _OlcutGrafigi(ad: 'Kural uygulama doğruluğu', aciklama: 'Yönetmeliğe göre doğru sonuç',
                      degerler: {for (final g in genel) g['model']: g['kural_dogrulugu']}),
                  _OlcutGrafigi(ad: 'Araç çağırma başarısı', aciklama: 'Doğru araç + doğru parametre',
                      degerler: {for (final g in genel) g['model']: g['arac_basarisi']}),
                  _OlcutGrafigi(ad: 'İlgili yönetmelik maddesini gösterme', aciklama: 'Cevapta doğru madde atfı',
                      degerler: {for (final g in genel) g['model']: g['madde_gosterme']}),
                ]),
              ),
              _Bolum(
                baslik: 'Kategorilere göre doğruluk',
                aciklama: 'Her kategoride 10 senaryo × 3 tekrar.',
                ikon: Icons.category_outlined,
                child: Column(children: [
                  for (final k in (deney['kategoriler'] as List))
                    _OlcutGrafigi(ad: '${k['kategori']}', degerler: Map<String, dynamic>.from(k['degerler'])),
                ]),
              ),
              _Bolum(
                baslik: 'Hata türleri',
                aciklama: 'Her modelin 150 çalıştırmasında hangi hatayı kaç kez yaptığı.',
                ikon: Icons.bug_report_outlined,
                child: _HataTablosu(hatalar: (deney['hatalar'] as List).cast<Map<String, dynamic>>()),
              ),
              _Bolum(
                baslik: 'Örnek test senaryoları',
                aciklama: 'Her kategoriden modeller arasındaki farkı en iyi gösteren senaryo (3 tekrar).',
                ikon: Icons.quiz_outlined,
                child: Column(children: [
                  for (final s in (deney['ornek_senaryolar'] as List)) _SenaryoKarti(s: s),
                ]),
              ),
              if (uyg['v2'] != null)
                _Bolum(
                  baslik: 'Uygulama testi: hazır sorular',
                  aciklama: '4 hazır soru × 6 farklı öğrenci = model başına 24 cevap; Python sonucuyla otomatik '
                      'karşılaştırıldı. v3: uygulama için iyileştirilmiş yönerge.',
                  ikon: Icons.phone_iphone,
                  child: _UygulamaTesti(v2: uyg['v2'], v3: uyg['v3']),
                ),
              _Bolum(
                baslik: 'Yönerge iyileştirmesi (v1 → v2)',
                aciklama: 'Cevap yönergesi iyileştirilince kural uygulama doğruluğu (450 çalıştırma).',
                ikon: Icons.trending_up,
                child: Column(children: [
                  for (final s in (o['surumler'] as List)) _SurumSatiri(s: s),
                ]),
              ),
              _Bolum(
                baslik: 'Hız, bellek ve bilgi getirme',
                aciklama: 'Tüm modeller 4-bit (Q4_K_M), bilgisayarda yerel olarak, internetsiz çalışır.',
                ikon: Icons.speed,
                child: _HizTablosu(genel: genel, getirme: o['bilgi_getirme']),
              ),
              const Padding(
                padding: EdgeInsets.fromLTRB(24, 8, 24, 0),
                child: Text(
                  'Kaynak: experiments/results/rapor.md ve deney kayıtları. Puanlama otomatiktir; '
                  'uygulama testi ayrıca elle değerlendirilmiştir (uygulama_kontrolu.md).',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 11.5, color: Colors.black45),
                ),
              ),
            ]);
          },
        ),
      );
}

String _yuzde(num? v) => v == null ? '–' : '%${sayi(v, 1)}';

class _Ozet extends StatelessWidget {
  const _Ozet({required this.deney, required this.genel});
  final Map<String, dynamic> deney;
  final List<Map<String, dynamic>> genel;

  @override
  Widget build(BuildContext context) {
    final enIyi = genel.reduce((a, b) => (a['kural_dogrulugu'] as num) >= (b['kural_dogrulugu'] as num) ? a : b);
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 16, 16, 4),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [Color(0xFF163A5C), Renk.ana, Color(0xFF2F6CA3)]),
        borderRadius: BorderRadius.circular(22),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          _Sayi(deger: '${deney['calistirma']}', ad: 'çalıştırma'),
          _Sayi(deger: '${deney['senaryo_sayisi']}', ad: 'senaryo'),
          const _Sayi(deger: '3', ad: 'model'),
          const _Sayi(deger: '3', ad: 'tekrar'),
        ]),
        const SizedBox(height: 14),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: Colors.white.withValues(alpha: 0.13), borderRadius: BorderRadius.circular(14)),
          child: Row(children: [
            const Icon(Icons.emoji_events, color: Color(0xFFFFD54F), size: 28),
            const SizedBox(width: 10),
            Expanded(
              child: Text.rich(TextSpan(style: const TextStyle(color: Colors.white, height: 1.35), children: [
                const TextSpan(text: 'En başarılı model: '),
                TextSpan(text: '${enIyi['ad']}', style: const TextStyle(fontWeight: FontWeight.w800)),
                TextSpan(text: '\nKural uygulama doğruluğu ${_yuzde(enIyi['kural_dogrulugu'] as num)}'),
              ])),
            ),
          ]),
        ),
      ]),
    );
  }
}

class _Sayi extends StatelessWidget {
  const _Sayi({required this.deger, required this.ad});
  final String deger, ad;
  @override
  Widget build(BuildContext context) => Expanded(
        child: Column(children: [
          Text(deger, style: const TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.w800)),
          Text(ad, style: const TextStyle(color: Colors.white70, fontSize: 12)),
        ]),
      );
}

class _Lejant extends StatelessWidget {
  const _Lejant();
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
        child: Wrap(alignment: WrapAlignment.center, spacing: 16, children: [
          for (final e in _modelAdlari.entries)
            Row(mainAxisSize: MainAxisSize.min, children: [
              Container(width: 12, height: 12, decoration: BoxDecoration(color: modelRenkleri[e.key], borderRadius: BorderRadius.circular(3))),
              const SizedBox(width: 6),
              Text(e.value, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
            ]),
        ]),
      );
}

class _Bolum extends StatelessWidget {
  const _Bolum({required this.baslik, required this.aciklama, required this.ikon, required this.child});
  final String baslik, aciklama;
  final IconData ikon;
  final Widget child;
  @override
  Widget build(BuildContext context) => Card(
        margin: const EdgeInsets.fromLTRB(16, 12, 16, 0),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Icon(ikon, color: Renk.ana, size: 20),
              const SizedBox(width: 8),
              Expanded(
                child: Text(baslik, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5, color: Renk.ana)),
              ),
            ]),
            const SizedBox(height: 3),
            Text(aciklama, style: const TextStyle(fontSize: 12, color: Colors.black54)),
            const SizedBox(height: 10),
            child,
          ]),
        ),
      );
}

/// Bir ölçüt için üç modelin yatay çubukları (0–100)
class _OlcutGrafigi extends StatelessWidget {
  const _OlcutGrafigi({required this.ad, required this.degerler, this.aciklama});
  final String ad;
  final String? aciklama;
  final Map<String, dynamic> degerler;

  @override
  Widget build(BuildContext context) {
    final enYuksek = degerler.values.whereType<num>().fold<num>(0, (a, b) => b > a ? b : a);
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(ad, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5)),
        if (aciklama != null) Text(aciklama!, style: const TextStyle(fontSize: 11.5, color: Colors.black45)),
        const SizedBox(height: 6),
        for (final m in _modelAdlari.keys)
          _Cubuk(
            etiket: _modelAdlari[m]!,
            renk: modelRenkleri[m]!,
            oran: ((degerler[m] as num?) ?? 0) / 100,
            yazi: _yuzde(degerler[m] as num?),
            vurgu: degerler[m] == enYuksek && enYuksek > 0,
          ),
      ]),
    );
  }
}

class _Cubuk extends StatelessWidget {
  const _Cubuk({required this.etiket, required this.renk, required this.oran, required this.yazi, this.vurgu = false});
  final String etiket, yazi;
  final Color renk;
  final double oran;
  final bool vurgu;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 2.5),
        child: Row(children: [
          SizedBox(width: 62, child: Text(etiket, style: const TextStyle(fontSize: 12, color: Colors.black54))),
          Expanded(
            child: LayoutBuilder(
              builder: (_, k) => Stack(children: [
                Container(height: 18, decoration: BoxDecoration(color: Colors.grey.shade100, borderRadius: BorderRadius.circular(6))),
                AnimatedContainer(
                  duration: const Duration(milliseconds: 600),
                  curve: Curves.easeOutCubic,
                  height: 18,
                  width: k.maxWidth * oran.clamp(0, 1),
                  decoration: BoxDecoration(color: renk, borderRadius: BorderRadius.circular(6)),
                ),
              ]),
            ),
          ),
          SizedBox(
            width: 58,
            child: Text(yazi,
                textAlign: TextAlign.right,
                style: TextStyle(fontSize: 12.5, fontWeight: vurgu ? FontWeight.w800 : FontWeight.w600, color: vurgu ? renk : Colors.black87)),
          ),
          SizedBox(width: 16, child: vurgu ? Icon(Icons.star, size: 14, color: renk) : null),
        ]),
      );
}

class _HataTablosu extends StatelessWidget {
  const _HataTablosu({required this.hatalar});
  final List<Map<String, dynamic>> hatalar;
  @override
  Widget build(BuildContext context) {
    final enCok = hatalar.expand((h) => (h['sayilar'] as Map).values.cast<num>()).fold<num>(1, (a, b) => b > a ? b : a);
    return Column(children: [
      for (final h in hatalar)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('${h['hata']}', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
            const SizedBox(height: 4),
            for (final m in _modelAdlari.keys)
              _Cubuk(
                etiket: _modelAdlari[m]!,
                renk: modelRenkleri[m]!.withValues(alpha: 0.8),
                oran: ((h['sayilar'][m] as num?) ?? 0) / enCok,
                yazi: '${h['sayilar'][m]} kez',
              ),
          ]),
        ),
      Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: Renk.zemin, borderRadius: BorderRadius.circular(10)),
        child: const Text(
          'Gemma 3\'ün baskın hatası var olmayan araç adı uydurmak (yanlış araç); Qwen2.5 ise sık sık hiç araç '
          'çağırmadan hesabı kendisi yapmaya çalışıyor.',
          style: TextStyle(fontSize: 12, height: 1.35),
        ),
      ),
    ]);
  }
}

class _SenaryoKarti extends StatelessWidget {
  const _SenaryoKarti({required this.s});
  final Map s;
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: Renk.zemin, borderRadius: BorderRadius.circular(14)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Etiket('${s['senaryo_id']}', renk: Renk.ana),
            const SizedBox(width: 6),
            Expanded(
              child: Text('${s['kategori']}',
                  maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: Colors.black54)),
            ),
          ]),
          const SizedBox(height: 6),
          Text('"${s['soru']}"', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5)),
          Text('Öğrenci: ${s['ogrenci_id']}', style: const TextStyle(fontSize: 11.5, color: Colors.black45)),
          const SizedBox(height: 8),
          Row(children: [
            for (final m in _modelAdlari.keys) Expanded(child: _SenaryoSonucu(model: m, r: s['sonuclar'][m])),
          ]),
        ]),
      );
}

class _SenaryoSonucu extends StatelessWidget {
  const _SenaryoSonucu({required this.model, required this.r});
  final String model;
  final Map r;
  @override
  Widget build(BuildContext context) {
    final dogru = (r['dogru'] as num).toInt(), toplam = (r['toplam'] as num).toInt();
    final renk = dogru == toplam ? Renk.basarili : dogru == 0 ? Renk.basarisiz : Renk.kosullu;
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 3),
      padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 4),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(10),
        border: Border(top: BorderSide(color: modelRenkleri[model]!, width: 3)),
      ),
      child: Column(children: [
        Text(_modelAdlari[model]!, style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: modelRenkleri[model])),
        const SizedBox(height: 2),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          Icon(dogru == toplam ? Icons.check_circle : dogru == 0 ? Icons.cancel : Icons.remove_circle, size: 15, color: renk),
          const SizedBox(width: 3),
          Text('$dogru/$toplam', style: TextStyle(fontWeight: FontWeight.w800, color: renk)),
        ]),
        Text(r['arac'] == null ? 'araç yok' : '${r['arac']}',
            maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 9.5, color: Colors.black45)),
      ]),
    );
  }
}

class _UygulamaTesti extends StatelessWidget {
  const _UygulamaTesti({required this.v2, required this.v3});
  final Map? v2, v3;
  @override
  Widget build(BuildContext context) {
    Widget satir(String m) {
      final a = v2?['modeller']?[m], b = v3?['modeller']?[m];
      return Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(_modelAdlari[m]!, style: TextStyle(fontWeight: FontWeight.w800, color: modelRenkleri[m])),
          if (a != null)
            _Cubuk(
              etiket: 'v2',
              renk: modelRenkleri[m]!.withValues(alpha: 0.45),
              oran: (a['dogru'] as num) / (a['toplam'] as num),
              yazi: '${a['dogru']}/${a['toplam']}',
            ),
          if (b != null && (b['toplam'] as num) > 0)
            _Cubuk(
              etiket: 'v3',
              renk: modelRenkleri[m]!,
              oran: (b['dogru'] as num) / (b['toplam'] as num),
              yazi: '${b['dogru']}/${b['toplam']}',
              vurgu: true,
            ),
        ]),
      );
    }

    final sorular = ((v3 ?? v2)?['sorular'] as List?) ?? [];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      for (final m in _modelAdlari.keys) satir(m),
      if (sorular.isNotEmpty) ...[
        const Divider(),
        Text('Soru bazında doğru cevap (${v3 != null ? 'v3' : 'v2'}, her soru 6 öğrenci)',
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
        const SizedBox(height: 6),
        for (final q in sorular)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(children: [
              Expanded(child: Text('${q['soru']}', style: const TextStyle(fontSize: 12.5))),
              for (final m in _modelAdlari.keys)
                Container(
                  width: 44,
                  margin: const EdgeInsets.only(left: 4),
                  padding: const EdgeInsets.symmetric(vertical: 3),
                  decoration: BoxDecoration(
                    color: modelRenkleri[m]!.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text('${q['degerler'][m]}/${q['toplam']}',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: modelRenkleri[m])),
                ),
            ]),
          ),
      ],
    ]);
  }
}

class _SurumSatiri extends StatelessWidget {
  const _SurumSatiri({required this.s});
  final Map s;
  @override
  Widget build(BuildContext context) {
    final m = '${s['model']}';
    final fark = ((s['v2'] as num?) ?? 0) - ((s['v1'] as num?) ?? 0);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Text('${s['ad']}', style: TextStyle(fontWeight: FontWeight.w800, color: modelRenkleri[m])),
          const Spacer(),
          Etiket('+${sayi(fark, 1)} puan', renk: Renk.basarili, ikon: Icons.arrow_upward),
        ]),
        _Cubuk(etiket: 'v1', renk: modelRenkleri[m]!.withValues(alpha: 0.4), oran: ((s['v1'] as num?) ?? 0) / 100, yazi: _yuzde(s['v1'] as num?)),
        _Cubuk(etiket: 'v2', renk: modelRenkleri[m]!, oran: ((s['v2'] as num?) ?? 0) / 100, yazi: _yuzde(s['v2'] as num?)),
      ]),
    );
  }
}

class _HizTablosu extends StatelessWidget {
  const _HizTablosu({required this.genel, required this.getirme});
  final List<Map<String, dynamic>> genel;
  final Map? getirme;
  @override
  Widget build(BuildContext context) {
    TableRow satir(List<Widget> h) => TableRow(children: [for (final x in h) Padding(padding: const EdgeInsets.symmetric(vertical: 6), child: x)]);
    const b = TextStyle(fontSize: 12, color: Colors.black54, fontWeight: FontWeight.w600);
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Table(columnWidths: const {0: FlexColumnWidth(1.3)}, children: [
        satir(const [Text('Model', style: b), Text('Ortanca süre', style: b), Text('Bellek', style: b)]),
        for (final g in genel)
          satir([
            Text('${g['ad']}', style: TextStyle(fontWeight: FontWeight.w700, color: modelRenkleri[g['model']])),
            Text('${sayi(g['ortanca_sure_sn'] as num, 1)} sn'),
            Text('${sayi(g['bellek_gb'] as num, 1)} GB'),
          ]),
      ]),
      if (getirme?['recall_at_5'] != null) ...[
        const Divider(),
        Row(children: [
          const Icon(Icons.manage_search, color: Renk.ana, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'Bilgi getirme (BGE-M3 + ChromaDB): geliştirme setinde Recall@5 = ${sayi(getirme!['recall_at_5'] as num, 3)}, '
              '50 deney senaryosunda ${sayi(getirme!['deney_recall_at_5'] as num, 3)}.',
              style: const TextStyle(fontSize: 12.5, height: 1.35),
            ),
          ),
        ]),
      ],
    ]);
  }
}
