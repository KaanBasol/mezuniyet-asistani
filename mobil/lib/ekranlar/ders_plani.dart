import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

/// Ders planlama: öğrenci bir sonraki yarıyıl için ders seçer; plan yönetmeliğe göre Python ile kontrol edilir
/// (AKTS sınırları, ön koşullar, üst yarıyıldan ders alma, başarısız derslerin önceliği).
///
/// "Önerilen" listesi mezuniyet eksiklerine göre oluşturulur: bu dönem açılan başarısız dersler, henüz
/// alınmamış zorunlu dersler ve yalnızca eksiği olan seçmeli gruplarının dersleri.
class DersPlaniSekmesi extends StatefulWidget {
  const DersPlaniSekmesi({super.key, required this.ogrenciId});
  final String ogrenciId;
  @override
  State<DersPlaniSekmesi> createState() => _DersPlaniSekmesiState();
}

const _grupAdlari = {
  'teknik_a_guz': 'Teknik seçmeli (A) – güz',
  'teknik_a_bahar': 'Teknik seçmeli (A) – bahar',
  'sosyal_guz': 'Sosyal seçmeli – güz',
  'sosyal_bahar': 'Sosyal seçmeli – bahar',
  'teknik_b': 'Teknik seçmeli (B)',
  'isletme': 'İşletmede mesleki eğitim',
};

/// Dersin açıldığı dönem: tek yarıyıllar güz, çiftler bahar; yarıyılı olmayan seçmeliler her iki dönem.
String? _acildigiDonem(Map d) {
  final yy = d['yariyil'] as int?;
  if (yy == null) return null;
  return yy.isOdd ? 'güz' : 'bahar';
}

class _DersPlaniSekmesiState extends State<DersPlaniSekmesi> {
  late Future<List<dynamic>> _veri = _getir();
  final _secili = <String>{};
  Map<String, dynamic>? _sonuc;
  bool _kontrolEdiliyor = false;
  String _filtre = 'Önerilen';

  Future<List<dynamic>> _getir() =>
      Future.wait([api.mufredat(), api.ogrenci(widget.ogrenciId), api.mezuniyet(widget.ogrenciId)]);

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
          final mez = v[2] as Map<String, dynamic>;

          final sonDurum = <String, String>{};
          for (final d in (ogr['dersler'] as List)) {
            sonDurum[d['kod']] = d['basari_durumu'] ?? '';
          }
          final gecilen = sonDurum.entries.where((e) => e.value != 'Başarısız').map((e) => e.key).toSet();
          final basarisiz = sonDurum.entries.where((e) => e.value == 'Başarısız').map((e) => e.key).toSet();
          final sonraki = ((ogr['tamamlanan_yariyil'] as int?) ?? 0) + 1;
          final donem = sonraki.isOdd ? 'güz' : 'bahar';
          final eksikGruplar = {for (final g in (mez['eksik_secmeli_gruplari'] as List? ?? [])) g['grup'] as String};

          bool buDonemAcik(Map d) {
            if (d['secmeli_grup'] == 'teknik_b' || d['secmeli_grup'] == 'isletme') return sonraki >= 7;
            final ad = _acildigiDonem(d);
            return ad == null || ad == donem;
          }

          final alinabilir = mufredat.where((d) => !gecilen.contains(d['kod'])).toList();
          final tekrar = <Map<String, dynamic>>[];
          final zorunlu = <Map<String, dynamic>>[];
          final secmeli = <Map<String, dynamic>>[];
          for (final d in alinabilir) {
            final yy = d['yariyil'] as int?;
            final onerilir = switch (_filtre) {
              'Önerilen' => buDonemAcik(d) &&
                  (basarisiz.contains(d['kod']) ||
                      (d['tur'] == 'zorunlu' && (yy ?? 99) <= sonraki) ||
                      (d['tur'] != 'zorunlu' && eksikGruplar.contains(d['secmeli_grup']) && (yy ?? 7) <= sonraki)),
              'Zorunlu' => d['tur'] == 'zorunlu',
              _ => true,
            };
            if (!onerilir) continue;
            if (basarisiz.contains(d['kod'])) {
              tekrar.add(d);
            } else if (d['tur'] == 'zorunlu') {
              zorunlu.add(d);
            } else {
              secmeli.add(d);
            }
          }
          int sirala(Map a, Map b) => ((a['yariyil'] as int?) ?? 99).compareTo((b['yariyil'] as int?) ?? 99);
          tekrar.sort(sirala);
          zorunlu.sort(sirala);
          secmeli.sort(sirala);

          final akts = mufredat.where((d) => _secili.contains(d['kod'])).fold<num>(0, (t, d) => t + d['akts']);

          Widget satir(Map<String, dynamic> d) {
            final eksikOnKosul =
                ((d['on_kosul'] as List?) ?? []).where((k) => !gecilen.contains(k)).cast<String>().toList();
            return _DersSatiri(
              d: d,
              secili: _secili.contains(d['kod']),
              tekrar: basarisiz.contains(d['kod']),
              onKosulSayisi: ((d['on_kosul'] as List?) ?? []).length,
              eksikOnKosul: eksikOnKosul,
              donemDisi: buDonemAcik(d) ? null : _acildigiDonem(d),
              grupAdi: _grupAdlari[d['secmeli_grup']],
              degisti: (s) => setState(() {
                s ? _secili.add(d['kod']) : _secili.remove(d['kod']);
                _sonuc = null;
              }),
            );
          }

          return Column(children: [
            Container(
              color: Colors.white,
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('$sonraki. yarıyıl (${donem == 'güz' ? 'Güz' : 'Bahar'}) için ders seçin',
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
                if (_filtre == 'Önerilen') _KalanKarti(mez: mez, donem: donem, mufredat: mufredat),
                if (tekrar.isEmpty && zorunlu.isEmpty && secmeli.isEmpty)
                  Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text(
                      _filtre == 'Önerilen'
                          ? 'Bu dönem (${donem == 'güz' ? 'Güz' : 'Bahar'}) alınması gereken ders yok.'
                          : 'Gösterilecek ders yok.',
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.black54),
                    ),
                  ),
                if (tekrar.isNotEmpty) ...[
                  const _BolumBasligi('Tekrar alınması gerekenler', Icons.replay, Renk.basarisiz),
                  for (final d in tekrar) satir(d),
                ],
                if (zorunlu.isNotEmpty) ...[
                  const _BolumBasligi('Zorunlu dersler', Icons.book_outlined, Renk.ana),
                  for (final d in zorunlu) satir(d),
                ],
                if (secmeli.isNotEmpty) ...[
                  const _BolumBasligi('Seçmeli dersler', Icons.bookmark_border, Renk.ana),
                  for (final d in secmeli) satir(d),
                ],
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

/// "Mezuniyet için kalan" özeti: eksik zorunlu dersler (açıldığı dönemle) ve eksik seçmeli grupları.
class _KalanKarti extends StatelessWidget {
  const _KalanKarti({required this.mez, required this.donem, required this.mufredat});
  final Map<String, dynamic> mez;
  final String donem;
  final List<Map<String, dynamic>> mufredat;

  @override
  Widget build(BuildContext context) {
    final zorunlu = (mez['eksik_zorunlu_dersler'] as List?) ?? [];
    final gruplar = (mez['eksik_secmeli_gruplari'] as List?) ?? [];
    final tamam = zorunlu.isEmpty && gruplar.isEmpty;
    final dersSozlugu = {for (final d in mufredat) d['kod']: d};
    final ozet = [
      if (zorunlu.isNotEmpty) '${zorunlu.length} zorunlu ders',
      if (gruplar.isNotEmpty) '${gruplar.fold<num>(0, (t, g) => t + (g['eksik'] as num))} seçmeli ders',
    ].join(', ');
    return Card(
      color: tamam ? Renk.basarili.withValues(alpha: 0.07) : const Color(0xFFE8F0FA),
      clipBehavior: Clip.antiAlias,
      child: ExpansionTile(
        // Eksik azsa açık, çoksa (ör. 1. sınıf öğrencisi) kapalı başlar; listeyi aşağı itmesin
        initiallyExpanded: zorunlu.length + gruplar.length <= 3,
        shape: const Border(),
        collapsedShape: const Border(),
        leading: Icon(tamam ? Icons.verified : Icons.flag_outlined, color: tamam ? Renk.basarili : Renk.ana),
        title: Text(tamam ? 'Ders açısından mezuniyet koşulları tamam' : 'Mezuniyet için kalan',
            style: TextStyle(fontWeight: FontWeight.w700, color: tamam ? Renk.basarili : Renk.ana)),
        subtitle: tamam ? null : Text(ozet, style: const TextStyle(fontSize: 13)),
        expandedCrossAxisAlignment: CrossAxisAlignment.start,
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
        children: [
          if (zorunlu.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text('Zorunlu dersler (${zorunlu.length})', style: const TextStyle(fontWeight: FontWeight.w600)),
            for (final d in zorunlu.take(5))
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  '• ${d['kod']} ${d['ad']}'
                  '${_donemNotu(dersSozlugu[d['kod']], donem)}',
                  style: const TextStyle(fontSize: 13),
                ),
              ),
            if (zorunlu.length > 5)
              Text('… ve ${zorunlu.length - 5} ders daha', style: const TextStyle(fontSize: 13, color: Colors.black54)),
          ],
          if (gruplar.isNotEmpty) ...[
            const SizedBox(height: 8),
            const Text('Seçmeli eksikleri', style: TextStyle(fontWeight: FontWeight.w600)),
            for (final g in gruplar)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('• ${_grupAdlari[g['grup']] ?? g['grup']}: ${g['eksik']} ders',
                    style: const TextStyle(fontSize: 13)),
              ),
          ],
        ],
      ),
    );
  }

  String _donemNotu(Map? d, String donem) {
    if (d == null) return '';
    final ad = _acildigiDonem(d);
    if (ad == null) return '';
    return ad == donem ? ' — bu dönem alınabilir' : ' — $ad döneminde açılır';
  }
}

class _BolumBasligi extends StatelessWidget {
  const _BolumBasligi(this.metin, this.ikon, this.renk);
  final String metin;
  final IconData ikon;
  final Color renk;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 4),
        child: Row(children: [
          Icon(ikon, size: 18, color: renk),
          const SizedBox(width: 8),
          Text(metin, style: TextStyle(fontWeight: FontWeight.w700, color: renk)),
        ]),
      );
}

class _DersSatiri extends StatelessWidget {
  const _DersSatiri({
    required this.d,
    required this.secili,
    required this.tekrar,
    required this.onKosulSayisi,
    required this.eksikOnKosul,
    required this.donemDisi,
    required this.grupAdi,
    required this.degisti,
  });
  final Map<String, dynamic> d;
  final bool secili, tekrar;
  final int onKosulSayisi;
  final List<String> eksikOnKosul;
  final String? donemDisi; // bu dönem açılmıyorsa açıldığı dönem
  final String? grupAdi;
  final void Function(bool) degisti;

  @override
  Widget build(BuildContext context) {
    final alinamaz = donemDisi != null;
    final bilgi = [
      '${d['akts']} AKTS',
      if (d['yariyil'] != null) '${d['yariyil']}. yarıyıl',
      if (d['tur'] != 'zorunlu' && grupAdi != null) grupAdi!,
    ].join(' · ');
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      child: CheckboxListTile(
        value: secili,
        onChanged: alinamaz ? null : (s) => degisti(s == true),
        controlAffinity: ListTileControlAffinity.trailing,
        contentPadding: const EdgeInsets.fromLTRB(16, 4, 8, 4),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Text('${d['kod']}  ${d['ad']}',
            style: TextStyle(fontWeight: FontWeight.w600, color: alinamaz ? Colors.black38 : null)),
        subtitle: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const SizedBox(height: 2),
          Text(bilgi, style: const TextStyle(fontSize: 13)),
          const SizedBox(height: 6),
          Wrap(spacing: 6, runSpacing: 4, children: [
            if (tekrar) const Etiket('Daha önce başarısız', renk: Renk.basarisiz, ikon: Icons.replay),
            if (alinamaz) Etiket('${donemDisi![0].toUpperCase()}${donemDisi!.substring(1)} döneminde açılır',
                renk: Colors.blueGrey, ikon: Icons.event_busy),
            if (onKosulSayisi > 0 && eksikOnKosul.isEmpty)
              const Etiket('Ön koşullar tamam', renk: Renk.basarili, ikon: Icons.check_circle_outline),
            if (eksikOnKosul.isNotEmpty)
              Etiket(
                  'Eksik ön koşul: ${eksikOnKosul.take(3).join(', ')}'
                  '${eksikOnKosul.length > 3 ? ' +${eksikOnKosul.length - 3}' : ''}',
                  renk: Renk.kosullu,
                  ikon: Icons.lock_outline),
          ]),
        ]),
      ),
    );
  }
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
