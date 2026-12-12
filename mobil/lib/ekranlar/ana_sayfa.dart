import 'package:material_ui/material_ui.dart';

import '../api.dart';
import '../bilesenler.dart';
import '../tema.dart';
import 'ogrenci_sayfasi.dart';
import 'transkript_yukle.dart';

/// Ana sayfa: sentetik öğrenci listesi, arama, transkript yükleme.
class AnaSayfa extends StatefulWidget {
  const AnaSayfa({super.key});
  @override
  State<AnaSayfa> createState() => _AnaSayfaState();
}

class _AnaSayfaState extends State<AnaSayfa> {
  late Future<List<dynamic>> _liste = api.ogrenciler();
  String _arama = '';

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

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Mezuniyet Asistanı', style: TextStyle(fontWeight: FontWeight.w700)),
            Text('KBÜ Bilgisayar Mühendisliği', style: TextStyle(fontSize: 12, color: Colors.white70)),
          ]),
          actions: [IconButton(icon: const Icon(Icons.settings_outlined), onPressed: _ayarlar, tooltip: 'Ayarlar')],
        ),
        floatingActionButton: FloatingActionButton.extended(
          onPressed: () async {
            final id = await Navigator.push<String>(
                context, MaterialPageRoute(builder: (_) => const TranskriptYukle()));
            _yenile();
            if (id != null) _ac(id);
          },
          icon: const Icon(Icons.upload_file),
          label: const Text('Transkript yükle'),
        ),
        body: Yukleyici<List<dynamic>>(
          gelecek: _liste,
          yenile: _yenile,
          olustur: (liste) {
            final filtre = liste.where((o) =>
                _arama.isEmpty ||
                '${o['ogrenci_id']} ${o['aciklama']}'.toLowerCase().contains(_arama.toLowerCase())).toList();
            return RefreshIndicator(
              onRefresh: () async => _yenile(),
              child: ListView(padding: const EdgeInsets.only(bottom: 96), children: [
                Container(
                  color: Renk.ana,
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                  child: TextField(
                    onChanged: (v) => setState(() => _arama = v),
                    decoration: const InputDecoration(
                        hintText: 'Öğrenci ara (ör. S028, mezuniyet)', prefixIcon: Icon(Icons.search)),
                  ),
                ),
                const _BilgiSeridi(),
                Baslik('Sentetik öğrenciler (${filtre.length})', ikon: Icons.people_alt_outlined),
                for (final o in filtre) _OgrenciKarti(o: o, onTap: () => _ac(o['ogrenci_id'])),
              ]),
            );
          },
        ),
      );
}

class _BilgiSeridi extends StatelessWidget {
  const _BilgiSeridi();
  @override
  Widget build(BuildContext context) => const Card(
        color: Color(0xFFE8F0FA),
        child: Padding(
          padding: EdgeInsets.all(14),
          child: Row(children: [
            Icon(Icons.info_outline, color: Renk.ana),
            SizedBox(width: 12),
            Expanded(
              child: Text(
                'Araştırma prototipi: veriler gerçek kişilere ait değildir ve sonuçlar resmî danışmanlık '
                'yerine geçmez.',
                style: TextStyle(fontSize: 13),
              ),
            ),
          ]),
        ),
      );
}

class _OgrenciKarti extends StatelessWidget {
  const _OgrenciKarti({required this.o, required this.onTap});
  final Map<String, dynamic> o;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final tamam = (o['tamamlanan_akts'] as num?) ?? 0;
    final mezun = o['mezun_olabilir'] == true;
    final gano = o['gano'] as num?;
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(children: [
            CircleAvatar(
              radius: 24,
              backgroundColor: Renk.ganoRengi(gano).withValues(alpha: 0.12),
              child: Text(sayi(gano), style: TextStyle(color: Renk.ganoRengi(gano), fontWeight: FontWeight.w700)),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(children: [
                  Text(o['ogrenci_id'], style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                  const SizedBox(width: 8),
                  Text('${o['tamamlanan_yariyil']}. yarıyıl', style: const TextStyle(color: Colors.black54)),
                  const Spacer(),
                  if (mezun)
                    const Etiket('Mezun olabilir', renk: Renk.basarili, ikon: Icons.school)
                  else
                    Etiket('${o['kalan_akts']} AKTS kaldı', renk: Renk.ana),
                ]),
                const SizedBox(height: 4),
                Text(o['aciklama'] ?? '', maxLines: 1, overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: Colors.black87, fontSize: 13)),
                const SizedBox(height: 8),
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: LinearProgressIndicator(
                    value: (tamam / 240).clamp(0, 1).toDouble(),
                    minHeight: 6,
                    backgroundColor: Colors.grey.shade200,
                    color: mezun ? Renk.basarili : Renk.ana,
                  ),
                ),
              ]),
            ),
          ]),
        ),
      ),
    );
  }
}
