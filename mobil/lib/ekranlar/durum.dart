import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';

/// Mezuniyet durumu: AKTS ilerlemesi, GANO, mezuniyet kararı ve nedenleri, başarısız dersler, dönem grafiği.
/// Bu ekrandaki tüm değerler Python hesaplama araçlarından gelir (dil modeli kullanılmaz).
class DurumSekmesi extends StatefulWidget {
  const DurumSekmesi({super.key, required this.ogrenciId, required this.asistanaGit});
  final String ogrenciId;
  final VoidCallback asistanaGit;
  @override
  State<DurumSekmesi> createState() => _DurumSekmesiState();
}

class _DurumSekmesiState extends State<DurumSekmesi> {
  late Future<List<dynamic>> _veri = _getir();

  Future<List<dynamic>> _getir() => Future.wait([
        api.mezuniyet(widget.ogrenciId),
        api.basarisiz(widget.ogrenciId),
        api.donemler(widget.ogrenciId),
      ]);

  @override
  Widget build(BuildContext context) => Yukleyici<List<dynamic>>(
        gelecek: _veri,
        yenile: () => setState(() => _veri = _getir()),
        olustur: (v) {
          final mez = v[0] as Map<String, dynamic>;
          final bas = v[1] as Map<String, dynamic>;
          final donem = v[2] as List<dynamic>;
          return ListView(padding: const EdgeInsets.only(top: 8, bottom: 24), children: [
            _KararKarti(mez: mez),
            _OzetKarti(mez: mez),
            if (donem.isNotEmpty) _DonemGrafigi(donemler: donem),
            _BasarisizKarti(bas: bas),
            Card(
              child: ListTile(
                leading: const Icon(Icons.chat_bubble_outline, color: Renk.ana),
                title: const Text('Asistana soru sor'),
                subtitle: const Text('Durumunuzu yönetmelik maddeleriyle açıklasın'),
                trailing: const Icon(Icons.chevron_right),
                onTap: widget.asistanaGit,
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 0),
              child: Text('Kaynak: ${mez['kaynak'] ?? ''}',
                  style: const TextStyle(fontSize: 12, color: Colors.black54)),
            ),
          ]);
        },
      );
}

class _KararKarti extends StatelessWidget {
  const _KararKarti({required this.mez});
  final Map<String, dynamic> mez;

  @override
  Widget build(BuildContext context) {
    final olur = mez['mezun_olabilir'] == true;
    final renk = olur ? Renk.basarili : Renk.basarisiz;
    final nedenler = (mez['nedenler'] as List?) ?? [];
    return Card(
      color: renk.withValues(alpha: 0.07),
      shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16), side: BorderSide(color: renk.withValues(alpha: 0.4))),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(olur ? Icons.verified : Icons.pending_actions, color: renk, size: 30),
            const SizedBox(width: 12),
            Expanded(
              child: Text(olur ? 'Mezuniyet koşullarını sağlıyorsunuz' : 'Henüz mezun olamazsınız',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: renk)),
            ),
          ]),
          for (final n in nedenler)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.circle, size: 7, color: renk),
                const SizedBox(width: 10),
                Expanded(child: Text('$n', style: const TextStyle(height: 1.35))),
              ]),
            ),
        ]),
      ),
    );
  }
}

class _OzetKarti extends StatelessWidget {
  const _OzetKarti({required this.mez});
  final Map<String, dynamic> mez;

  @override
  Widget build(BuildContext context) {
    final tamam = (mez['tamamlanan_akts'] as num?) ?? 0;
    final gano = mez['gano'] as num?;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(children: [
          SizedBox(
            width: 104,
            height: 104,
            child: Stack(fit: StackFit.expand, children: [
              CircularProgressIndicator(
                value: (tamam / 240).clamp(0, 1).toDouble(),
                strokeWidth: 10,
                backgroundColor: Colors.grey.shade200,
                color: Renk.ana,
                strokeCap: StrokeCap.round,
              ),
              Center(
                child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Text('$tamam', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
                  const Text('/ 240 AKTS', style: TextStyle(fontSize: 11, color: Colors.black54)),
                ]),
              ),
            ]),
          ),
          const SizedBox(width: 20),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('GANO', style: TextStyle(color: Colors.black54)),
              Text(sayi(gano),
                  style: TextStyle(fontSize: 32, fontWeight: FontWeight.w800, color: Renk.ganoRengi(gano))),
              Text(gano != null && gano < 2 ? 'Mezuniyet için en az 2,00 gerekir' : 'Mezuniyet sınırı: 2,00',
                  style: const TextStyle(fontSize: 12, color: Colors.black54)),
              const SizedBox(height: 10),
              Text('Kalan: ${mez['kalan_akts']} AKTS', style: const TextStyle(fontWeight: FontWeight.w600)),
            ]),
          ),
        ]),
      ),
    );
  }
}

/// Dönem ortalamalarını sütun grafiği olarak gösterir (ek paket gerektirmeden).
class _DonemGrafigi extends StatelessWidget {
  const _DonemGrafigi({required this.donemler});
  final List<dynamic> donemler;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Dönem ortalamaları', style: TextStyle(fontWeight: FontWeight.w700, color: Renk.ana)),
            const SizedBox(height: 4),
            const Text('Sütun: dönem ortalaması · çizgi üstü: o döneme kadarki GANO',
                style: TextStyle(fontSize: 11, color: Colors.black54)),
            const SizedBox(height: 12),
            SizedBox(
              height: 150,
              child: Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
                for (final d in donemler)
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 3),
                      child: Column(mainAxisAlignment: MainAxisAlignment.end, children: [
                        Text(sayi(d['gano']), style: const TextStyle(fontSize: 10, color: Colors.black54)),
                        const SizedBox(height: 2),
                        Container(
                          height: 100 * (((d['donem_ortalamasi'] as num?) ?? 0) / 4).clamp(0.02, 1).toDouble(),
                          decoration: BoxDecoration(
                            color: Renk.ganoRengi(d['donem_ortalamasi'] as num?),
                            borderRadius: BorderRadius.circular(6),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text('${d['yariyil']}.', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600)),
                      ]),
                    ),
                  ),
              ]),
            ),
          ]),
        ),
      );
}

class _BasarisizKarti extends StatelessWidget {
  const _BasarisizKarti({required this.bas});
  final Map<String, dynamic> bas;

  @override
  Widget build(BuildContext context) {
    final basarisiz = (bas['basarisiz_dersler'] as List?) ?? [];
    final kosullu = (bas['kosullu_gecilen_dersler'] as List?) ?? [];
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 8, 16, 4),
            child: Text('Tekrar alınması gereken dersler',
                style: TextStyle(fontWeight: FontWeight.w700, color: Renk.ana)),
          ),
          if (basarisiz.isEmpty)
            const ListTile(
              leading: Icon(Icons.check_circle, color: Renk.basarili),
              title: Text('Başarısız dersiniz yok'),
            ),
          for (final d in basarisiz)
            ListTile(
              dense: true,
              leading: Etiket('${d['harf'] ?? ''}', renk: Renk.basarisiz),
              title: Text('${d['kod']} ${d['ad']}'),
              subtitle: Text('${d['akts']} AKTS · ${d['tekrar_donemi']} döneminde tekrar alınmalı'),
            ),
          if (bas['dc_tekrari_gerekli'] == true && kosullu.isNotEmpty)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
              child: Text(
                  'GANO 2,00\'nin altında olduğu için DC notlu derslerden tekrar almanız gerekir: '
                  '${kosullu.map((d) => d['kod']).join(', ')}',
                  style: const TextStyle(color: Renk.kosullu)),
            ),
        ]),
      ),
    );
  }
}
