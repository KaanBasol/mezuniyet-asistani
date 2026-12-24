import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';
import 'ogrenci_sayfasi.dart';
import 'sonuclar.dart';
import 'transkript_yukle.dart';

/// Ana sayfa: özet istatistikler, filtreler ve sınıflara göre gruplanmış sentetik öğrenci listesi.
class AnaSayfa extends StatefulWidget {
  const AnaSayfa({super.key});
  @override
  State<AnaSayfa> createState() => _AnaSayfaState();
}

/// Liste filtreleri: ad, ikon ve öğrencinin filtreye uyup uymadığı
final _filtreler = <(String, IconData, bool Function(Map))>[
  ('Tümü', Icons.groups_outlined, (_) => true),
  ('Mezun olabilir', Icons.school_outlined, (o) => o['mezun_olabilir'] == true),
  ('Kalan dersi var', Icons.replay, (o) => ((o['basarisiz_ders_sayisi'] as num?) ?? 0) > 0),
  ('GANO < 2,00', Icons.trending_down, (o) => ((o['gano'] as num?) ?? 4) < 2),
  ('Uzatmada', Icons.more_time, (o) => ((o['tamamlanan_yariyil'] as num?) ?? 0) > 8),
];

/// Tamamlanan yarıyıla göre sınıf grubu
String _sinif(Map o) {
  final yy = (o['tamamlanan_yariyil'] as num?)?.toInt() ?? 0;
  if (yy > 8) return 'Uzatmadaki öğrenciler';
  if (yy <= 2) return '1. sınıf';
  return '${(yy + 1) ~/ 2}. sınıf';
}

class _AnaSayfaState extends State<AnaSayfa> {
  late Future<List<dynamic>> _liste = api.ogrenciler();
  String _arama = '';
  int _filtre = 0;

  void _yenile() => setState(() => _liste = api.ogrenciler());

  Future<void> _ayarlar() async {
    final c = TextEditingController(text: api.tabanAdres);
    final yeni = await showDialog<String>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Sunucu adresi'),
        content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Bilgisayardaki sunucunun adresi (ör. http://192.168.1.20:8000)',
              style: TextStyle(color: Colors.black54)),
          const SizedBox(height: 12),
          TextField(controller: c, keyboardType: TextInputType.url),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Vazgeç')),
          FilledButton(onPressed: () => Navigator.pop(context, c.text.trim()), child: const Text('Kaydet')),
        ],
      ),
    );
    if (yeni != null && yeni.isNotEmpty) {
      api.tabanAdres = yeni.endsWith('/') ? yeni.substring(0, yeni.length - 1) : yeni;
      _yenile();
    }
  }

  void _ac(String id) => Navigator.push(context, MaterialPageRoute(builder: (_) => OgrenciSayfasi(ogrenciId: id)))
      .then((_) => _yenile());

  Future<void> _yukle() async {
    final id = await Navigator.push<String>(context, MaterialPageRoute(builder: (_) => const TranskriptYukle()));
    _yenile();
    if (id != null) _ac(id);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        floatingActionButton: FloatingActionButton.extended(
          onPressed: _yukle,
          icon: const Icon(Icons.person_add_alt_1),
          label: const Text('Yeni öğrenci'),
        ),
        body: FutureBuilder<List<dynamic>>(
          future: _liste,
          builder: (context, durum) {
            final liste = (durum.data ?? const []).cast<Map<String, dynamic>>();
            final sentetik = liste.where((o) => '${o['ogrenci_id']}'.startsWith('S')).toList();
            final yuklenen = liste.where((o) => !'${o['ogrenci_id']}'.startsWith('S')).toList();
            final q = _arama.toLowerCase();
            bool uyar(Map o) =>
                _filtreler[_filtre].$3(o) &&
                (q.isEmpty || '${o['ogrenci_id']} ${o['aciklama']}'.toLowerCase().contains(q));

            // Sınıflara göre gruplama (sıra korunur: 1. sınıf → Uzatma)
            final gruplar = <String, List<Map<String, dynamic>>>{};
            for (final g in ['1. sınıf', '2. sınıf', '3. sınıf', '4. sınıf', 'Uzatmadaki öğrenciler']) {
              final ogr = sentetik.where((o) => _sinif(o) == g && uyar(o)).toList()
                ..sort((a, b) => (a['tamamlanan_yariyil'] as num).compareTo(b['tamamlanan_yariyil'] as num));
              if (ogr.isNotEmpty) gruplar[g] = ogr;
            }
            final yuklenenFiltreli = yuklenen.where(uyar).toList();
            final gosterilen = gruplar.values.fold<int>(0, (t, l) => t + l.length) + yuklenenFiltreli.length;

            return RefreshIndicator(
              onRefresh: () async => _yenile(),
              child: CustomScrollView(slivers: [
                // Üst bölüm sunucuya bağlanılamasa da görünür
                SliverToBoxAdapter(
                  child: _Ust(
                    sentetik: sentetik,
                    ayarlar: _ayarlar,
                    aramaDegisti: (v) => setState(() => _arama = v),
                  ),
                ),
                if (durum.hasError)
                  SliverToBoxAdapter(child: HataKutusu(mesaj: '${durum.error}', yenile: _yenile))
                else if (!durum.hasData)
                  const SliverToBoxAdapter(
                    child: Padding(padding: EdgeInsets.all(48), child: Center(child: CircularProgressIndicator())),
                  )
                else ...[
                  SliverToBoxAdapter(
                    child: SizedBox(
                      height: 52,
                      child: ListView(
                        scrollDirection: Axis.horizontal,
                        padding: const EdgeInsets.fromLTRB(16, 10, 16, 4),
                        children: [
                          for (var i = 0; i < _filtreler.length; i++)
                            Padding(
                              padding: const EdgeInsets.only(right: 8),
                              child: FilterChip(
                                avatar: Icon(_filtreler[i].$2, size: 16,
                                    color: _filtre == i ? Renk.ana : Colors.black54),
                                label: Text(
                                  '${_filtreler[i].$1} (${liste.where(_filtreler[i].$3).length})',
                                  style: const TextStyle(fontSize: 12.5),
                                ),
                                showCheckmark: false,
                                selected: _filtre == i,
                                onSelected: (_) => setState(() => _filtre = i),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                  if (gosterilen == 0)
                    const SliverToBoxAdapter(
                      child: Padding(
                        padding: EdgeInsets.all(40),
                        child: Text('Bu filtreye uyan öğrenci yok.',
                            textAlign: TextAlign.center, style: TextStyle(color: Colors.black54)),
                      ),
                    ),
                  for (final g in gruplar.entries) ...[
                    SliverToBoxAdapter(child: _GrupBasligi(ad: g.key, sayi: g.value.length)),
                    SliverList.list(children: [
                      for (final o in g.value) _OgrenciKarti(o: o, onTap: () => _ac(o['ogrenci_id'])),
                    ]),
                  ],
                  if (yuklenenFiltreli.isNotEmpty) ...[
                    SliverToBoxAdapter(
                        child: _GrupBasligi(ad: 'Yüklenen transkriptler', sayi: yuklenenFiltreli.length)),
                    SliverList.list(children: [
                      for (final o in yuklenenFiltreli) _OgrenciKarti(o: o, onTap: () => _ac(o['ogrenci_id'])),
                    ]),
                  ],
                  const SliverToBoxAdapter(child: _AltNot()),
                ],
                const SliverToBoxAdapter(child: SizedBox(height: 96)),
              ]),
            );
          },
        ),
      );
}

/// Üst bölüm: başlık, arama kutusu ve dört özet kutucuğu
class _Ust extends StatelessWidget {
  const _Ust({required this.sentetik, required this.ayarlar, required this.aramaDegisti});
  final List<Map<String, dynamic>> sentetik;
  final VoidCallback ayarlar;
  final ValueChanged<String> aramaDegisti;

  @override
  Widget build(BuildContext context) {
    final mezun = sentetik.where((o) => o['mezun_olabilir'] == true).length;
    final kalan = sentetik.where((o) => ((o['basarisiz_ders_sayisi'] as num?) ?? 0) > 0).length;
    final ganolar = sentetik.map((o) => o['gano'] as num?).whereType<num>().toList();
    final ortGano = ganolar.isEmpty ? null : ganolar.reduce((a, b) => a + b) / ganolar.length;

    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFF163A5C), Renk.ana, Color(0xFF2F6CA3)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.vertical(bottom: Radius.circular(28)),
      ),
      child: SafeArea(
        bottom: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 12, 12, 20),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(14)),
                child: const Icon(Icons.school, color: Colors.white, size: 26),
              ),
              const SizedBox(width: 12),
              const Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('Mezuniyet Asistanı',
                      style: TextStyle(color: Colors.white, fontSize: 21, fontWeight: FontWeight.w800)),
                  Text('KBÜ Bilgisayar Mühendisliği · Araştırma prototipi',
                      style: TextStyle(color: Colors.white70, fontSize: 12.5)),
                ]),
              ),
              IconButton(
                icon: const Icon(Icons.settings_outlined, color: Colors.white),
                onPressed: ayarlar,
                tooltip: 'Sunucu ayarları',
              ),
            ]),
            const SizedBox(height: 16),
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: TextField(
                onChanged: aramaDegisti,
                decoration: const InputDecoration(
                  hintText: 'Öğrenci ara (ör. S028, kalmış, mezun)',
                  prefixIcon: Icon(Icons.search),
                  isDense: true,
                ),
              ),
            ),
            const SizedBox(height: 16),
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Row(children: [
                _Kutucuk(deger: sentetik.isEmpty ? '–' : '${sentetik.length}', ad: 'Öğrenci', ikon: Icons.groups),
                _Kutucuk(deger: sentetik.isEmpty ? '–' : '$mezun', ad: 'Mezun\nolabilir', ikon: Icons.school),
                _Kutucuk(deger: sentetik.isEmpty ? '–' : '$kalan', ad: 'Kalan\ndersi var', ikon: Icons.replay),
                _Kutucuk(deger: sayi(ortGano), ad: 'Ortalama\nGANO', ikon: Icons.insights),
              ]),
            ),
            const SizedBox(height: 12),
            // Araştırma sonuçları sayfası: deneyin grafikleri
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Material(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                child: InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SonuclarSayfasi())),
                  child: const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                    child: Row(children: [
                      Icon(Icons.bar_chart_rounded, color: Renk.ana),
                      SizedBox(width: 10),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text('Araştırma sonuçları',
                              style: TextStyle(fontWeight: FontWeight.w800, color: Renk.ana, fontSize: 14.5)),
                          Text('450 çalıştırmalık model karşılaştırması ve grafikler',
                              style: TextStyle(fontSize: 12, color: Colors.black54)),
                        ]),
                      ),
                      Icon(Icons.chevron_right, color: Renk.ana),
                    ]),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),
            const Row(children: [
              Icon(Icons.verified_user_outlined, color: Colors.white70, size: 15),
              SizedBox(width: 6),
              Expanded(
                child: Text('Veriler sentetiktir, gerçek kişilere ait değildir (KVKK).',
                    style: TextStyle(color: Colors.white70, fontSize: 12)),
              ),
            ]),
          ]),
        ),
      ),
    );
  }
}

class _Kutucuk extends StatelessWidget {
  const _Kutucuk({required this.deger, required this.ad, required this.ikon});
  final String deger, ad;
  final IconData ikon;
  @override
  Widget build(BuildContext context) => Expanded(
        child: Container(
          margin: const EdgeInsets.symmetric(horizontal: 3),
          padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 6),
          decoration: BoxDecoration(
            color: Colors.white.withValues(alpha: 0.13),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.white.withValues(alpha: 0.18)),
          ),
          child: Column(children: [
            Icon(ikon, color: Colors.white70, size: 18),
            const SizedBox(height: 4),
            Text(deger, style: const TextStyle(color: Colors.white, fontSize: 20, fontWeight: FontWeight.w800)),
            Text(ad,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white70, fontSize: 10.5, height: 1.15)),
          ]),
        ),
      );
}

class _GrupBasligi extends StatelessWidget {
  const _GrupBasligi({required this.ad, required this.sayi});
  final String ad;
  final int sayi;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 4),
        child: Row(children: [
          Text(ad, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800, color: Renk.ana)),
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 1),
            decoration: BoxDecoration(color: Renk.ana.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(10)),
            child: Text('$sayi', style: const TextStyle(color: Renk.ana, fontWeight: FontWeight.w700, fontSize: 12)),
          ),
          const SizedBox(width: 10),
          Expanded(child: Divider(color: Colors.grey.shade300)),
        ]),
      );
}

class _OgrenciKarti extends StatelessWidget {
  const _OgrenciKarti({required this.o, required this.onTap});
  final Map<String, dynamic> o;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final tamam = (o['tamamlanan_akts'] as num?) ?? 0;
    final oran = (tamam / 240).clamp(0, 1).toDouble();
    final mezun = o['mezun_olabilir'] == true;
    final gano = o['gano'] as num?;
    final kalanDers = (o['basarisiz_ders_sayisi'] as num?)?.toInt() ?? 0;
    final durumRengi = mezun
        ? Renk.basarili
        : (gano != null && gano < 2)
            ? Renk.basarisiz
            : kalanDers > 0
                ? Renk.kosullu
                : Renk.ana;

    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: IntrinsicHeight(
          child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Container(width: 5, color: durumRengi), // soldaki renkli şerit: öğrencinin genel durumu
            Expanded(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(12, 12, 8, 12),
                child: Row(children: [
                  // AKTS ilerleme halkası, ortasında GANO
                  SizedBox(
                    width: 56,
                    height: 56,
                    child: Stack(alignment: Alignment.center, children: [
                      SizedBox.expand(
                        child: CircularProgressIndicator(
                          value: oran,
                          strokeWidth: 5,
                          strokeCap: StrokeCap.round,
                          backgroundColor: Colors.grey.shade200,
                          color: mezun ? Renk.basarili : Renk.ana,
                        ),
                      ),
                      Column(mainAxisSize: MainAxisSize.min, children: [
                        Text(sayi(gano),
                            style: TextStyle(
                                fontWeight: FontWeight.w800, fontSize: 14, color: Renk.ganoRengi(gano))),
                        const Text('GANO', style: TextStyle(fontSize: 8.5, color: Colors.black45)),
                      ]),
                    ]),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Row(children: [
                        Text(o['ogrenci_id'],
                            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5, color: Renk.ana)),
                        const SizedBox(width: 8),
                        Text('${o['tamamlanan_yariyil']}. yarıyıl · $tamam/240 AKTS',
                            style: const TextStyle(color: Colors.black54, fontSize: 12)),
                      ]),
                      const SizedBox(height: 3),
                      Text(o['aciklama'] ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13.5, height: 1.3)),
                      const SizedBox(height: 8),
                      Wrap(spacing: 6, runSpacing: 4, children: [
                        if (mezun)
                          const Etiket('Mezun olabilir', renk: Renk.basarili, ikon: Icons.school)
                        else if (((o['kalan_akts'] as num?) ?? 1) <= 0)
                          const Etiket('AKTS tamam', renk: Renk.ana, ikon: Icons.check)
                        else
                          Etiket('${o['kalan_akts']} AKTS kaldı', renk: Renk.ana, ikon: Icons.flag_outlined),
                        if (kalanDers > 0)
                          Etiket('$kalanDers dersten kaldı', renk: Renk.basarisiz, ikon: Icons.replay),
                        if (gano != null && gano < 2)
                          const Etiket('GANO yetersiz', renk: Renk.basarisiz, ikon: Icons.trending_down),
                      ]),
                    ]),
                  ),
                  const Icon(Icons.chevron_right, color: Colors.black26),
                ]),
              ),
            ),
          ]),
        ),
      ),
    );
  }
}

class _AltNot extends StatelessWidget {
  const _AltNot();
  @override
  Widget build(BuildContext context) => const Padding(
        padding: EdgeInsets.fromLTRB(24, 20, 24, 0),
        child: Text(
          'Araştırma prototipi: sonuçlar resmî akademik danışmanlık yerine geçmez. '
          'Hesaplamalar KBÜ Önlisans ve Lisans Eğitim-Öğretim ve Sınav Yönetmeliği\'ne göre yapılır.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 11.5, color: Colors.black45),
        ),
      );
}
