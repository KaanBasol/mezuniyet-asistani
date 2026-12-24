import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../bilesenler.dart';
import '../tema.dart';

/// Bir model cevabının kartı: cevap metni, uyarılar, araç/süre etiketleri ve "Nasıl cevapladı?" paneli.
/// Asistan sohbetinde ve model karşılaştırma ekranında ortak kullanılır.
class CevapKarti extends StatelessWidget {
  const CevapKarti({super.key, required this.m, this.margin, this.beklenenArac});
  final Map<String, dynamic> m;
  final EdgeInsetsGeometry? margin;

  /// Hazır sorularda doğru araç bilinir; verilirse "doğru araç / yanlış araç" etiketi gösterilir.
  final String? beklenenArac;

  @override
  Widget build(BuildContext context) {
    final arac = m['arac'];
    final cevap = (m['cevap'] ?? '').toString();
    return Card(
      margin: margin,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (cevap.isNotEmpty) Text(duzMetin(cevap), style: const TextStyle(height: 1.4)),
          if (m['cevap_uyarisi'] != null)
            UyariSatiri(metin: '${m['cevap_uyarisi']}', ikon: Icons.data_object, renk: Renk.basarisiz),
          if (((m['yeniden_denemeler'] as List?) ?? []).isNotEmpty)
            UyariSatiri(
              metin: 'Model ilk denemede ${((m['yeniden_denemeler'] as List).contains('arac_adimi')) ? 'araç çağrısını doğru biçimde yazamadı' : 'düz metin yerine JSON yazdı'}; '
                  'bir kez daha istendi.',
              ikon: Icons.replay,
              renk: Colors.blueGrey,
            ),
          if (m['duzeltilen_arac'] != null)
            UyariSatiri(
              metin: 'Model listede olmayan "${m['duzeltilen_arac']}" aracını yazdı; en yakın geçerli araç '
                  '(${m['arac']}) kullanıldı.',
              ikon: Icons.build_circle_outlined,
              renk: Renk.kosullu,
            ),
          if (m['duzeltilen_ogrenci_id'] != null)
            UyariSatiri(
              metin: 'Model aracı başka bir öğrenci numarasıyla (${m['duzeltilen_ogrenci_id']}) çağırdı; '
                  'gizlilik için ${m['parametreler']?['ogrenci_id'] ?? 'sizin'} numaranızla düzeltildi.',
              ikon: Icons.shield_outlined,
              renk: Renk.kosullu,
            ),
          const SizedBox(height: 10),
          Wrap(spacing: 6, runSpacing: 6, children: [
            Etiket('${m['model']}', renk: Renk.ana, ikon: Icons.memory),
            if (arac == null || arac == 'yok')
              const Etiket('araç çağrılmadı', renk: Renk.kosullu, ikon: Icons.build_outlined)
            else if (m['arac_basarili'] == false)
              Etiket('geçersiz araç: $arac', renk: Renk.basarisiz, ikon: Icons.error_outline)
            else
              Etiket('$arac', renk: Renk.basarili, ikon: Icons.build_outlined),
            if (beklenenArac != null)
              arac == beklenenArac && m['arac_basarili'] != false && m['duzeltilen_arac'] == null
                  ? const Etiket('doğru araç', renk: Renk.basarili, ikon: Icons.check_circle_outline)
                  : const Etiket('yanlış araç', renk: Renk.basarisiz, ikon: Icons.cancel_outlined),
            if (beklenenArac != null && m['kontrol'] != null)
              m['kontrol']['dogru'] == true
                  ? const Etiket('doğru sonuç', renk: Renk.basarili, ikon: Icons.verified_outlined)
                  : Etiket('yanlış sonuç (doğrusu: ${'${m['kontrol']['beklenen']}'.replaceAll('.', ',')})',
                      renk: Renk.basarisiz, ikon: Icons.report_gmailerrorred),
            Etiket('${sayi(m['sure_sn'] as num?, 1)} sn', renk: Colors.blueGrey, ikon: Icons.timer_outlined),
          ]),
          NasilCevapladi(m: m),
          Text(m['uyari'] ?? '', style: const TextStyle(fontSize: 11, color: Colors.black45)),
          const SizedBox(height: 4),
        ]),
      ),
    );
  }
}

/// Ajanın adımlarını sırayla gösterir: bilgi getirme → modelin araç çağrısı → Python hesabı → cevap.
class NasilCevapladi extends StatelessWidget {
  const NasilCevapladi({super.key, required this.m});
  final Map<String, dynamic> m;

  @override
  Widget build(BuildContext context) {
    final maddeler = (m['ilgili_maddeler'] as List?) ?? [];
    final arac = m['arac'];
    final aracSonucu = m['arac_sonucu'];
    final aracHatali = m['arac_basarili'] == false;
    final ayristirma = switch (m['ayristirma']) {
      'json' => 'JSON biçiminde okundu',
      'cagri_ifadesi' => 'fonksiyon çağrısı biçiminde okundu',
      'basarisiz' => 'araç çağrısı olarak okunamadı',
      _ => null,
    };
    final aracSure = m['sure_arac_secimi_sn'] as num?;
    final toplam = m['sure_sn'] as num?;

    return Theme(
      data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
      child: ExpansionTile(
        tilePadding: EdgeInsets.zero,
        childrenPadding: const EdgeInsets.only(bottom: 8),
        leading: const Icon(Icons.account_tree_outlined, color: Renk.ana),
        title: const Text('Nasıl cevapladı?', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
        subtitle: Text('${maddeler.length} yönetmelik maddesi · ${arac ?? 'araç yok'} · 4 adım',
            style: const TextStyle(fontSize: 12, color: Colors.black54)),
        children: [
          _Adim(
            no: 1,
            baslik: 'Yönetmelikten ilgili maddeler bulundu',
            aciklama: 'BGE-M3 ile soruya en yakın ${maddeler.length} madde getirildi (RAG). Dokunarak metni okuyun.',
            renk: Renk.ana,
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              for (final p in maddeler)
                InkWell(
                  onTap: () => _maddeGoster(context, p),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      const Icon(Icons.gavel, size: 15, color: Colors.black54),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text('${p['belge']} · Madde ${p['madde']}'
                            '${(p['baslik'] ?? '').toString().isNotEmpty ? ' — ${p['baslik']}' : ''}',
                            style: const TextStyle(fontSize: 12.5, color: Renk.ana)),
                      ),
                    ]),
                  ),
                ),
            ]),
          ),
          _Adim(
            no: 2,
            baslik: 'Model bir hesaplama aracı seçti',
            aciklama: [
              if (ayristirma != null) 'Modelin çıktısı $ayristirma',
              if (aracSure != null) '${sayi(aracSure, 1)} sn',
              if (((m['yeniden_denemeler'] as List?) ?? []).contains('arac_adimi')) 'ikinci denemede',
              if (m['duzeltilen_arac'] != null) 'araç adı düzeltildi: ${m['duzeltilen_arac']} → ${m['arac']}',
            ].join(' · '),
            renk: aracHatali ? Renk.basarisiz : Renk.ana,
            child: _KodKutusu((m['arac_cikti_ham'] ?? '').toString().trim()),
          ),
          _Adim(
            no: 3,
            baslik: aracHatali ? 'Python aracı çalışamadı' : 'Python aracı kesin sonucu hesapladı',
            aciklama: aracHatali
                ? 'Model var olmayan bir araç ya da hatalı parametre yazdı; hesap yapılmadı.'
                : 'Hesap dil modeline değil, yönetmelik kurallarını uygulayan koda yaptırılır.',
            renk: aracHatali ? Renk.basarisiz : Renk.basarili,
            child: _KodKutusu(_jsonKisalt(aracSonucu)),
          ),
          _Adim(
            no: 4,
            baslik: 'Model sonucu Türkçe açıkladı',
            aciklama: [
              if (toplam != null) 'toplam ${sayi(toplam, 1)} sn',
              if (m['cevap_uyarisi'] != null) 'cevap biçimi düzeltildi',
              if (((m['yeniden_denemeler'] as List?) ?? []).contains('cevap_adimi')) 'ikinci denemede',
            ].join(' · '),
            renk: Renk.ana,
            son: true,
            child: (m['ham_cevap'] ?? '') != (m['cevap'] ?? '')
                ? _KodKutusu('Ham çıktı:\n${(m['ham_cevap'] ?? '').toString().trim()}')
                : null,
          ),
        ],
      ),
    );
  }

  static String _jsonKisalt(dynamic v) {
    if (v == null) return '—';
    final s = const JsonEncoder.withIndent('  ').convert(v);
    return s.length > 900 ? '${s.substring(0, 900)}\n…' : s;
  }

  static void _maddeGoster(BuildContext context, Map p) => showModalBottomSheet(
        context: context,
        showDragHandle: true,
        isScrollControlled: true,
        builder: (_) => DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.6,
          builder: (_, c) => ListView(controller: c, padding: const EdgeInsets.all(20), children: [
            Text('${p['belge']} · Madde ${p['madde']}',
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
            if ((p['baslik'] ?? '').toString().isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('${p['baslik']}', style: const TextStyle(color: Colors.black54)),
              ),
            const SizedBox(height: 12),
            Text('${p['metin']}', style: const TextStyle(height: 1.45)),
          ]),
        ),
      );
}

/// Zaman çizelgesi biçiminde tek adım: solda numaralı daire ve dikey çizgi.
class _Adim extends StatelessWidget {
  const _Adim({
    required this.no,
    required this.baslik,
    required this.aciklama,
    required this.renk,
    this.child,
    this.son = false,
  });
  final int no;
  final String baslik, aciklama;
  final Color renk;
  final Widget? child;
  final bool son;

  @override
  Widget build(BuildContext context) => IntrinsicHeight(
        child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Column(children: [
            CircleAvatar(
              radius: 12,
              backgroundColor: renk,
              child: Text('$no', style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w700)),
            ),
            if (!son) Expanded(child: Container(width: 2, color: renk.withValues(alpha: 0.25))),
          ]),
          const SizedBox(width: 10),
          Expanded(
            child: Padding(
              padding: EdgeInsets.only(bottom: son ? 0 : 14),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const SizedBox(height: 2),
                Text(baslik, style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13.5, color: renk)),
                if (aciklama.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 2),
                    child: Text(aciklama, style: const TextStyle(fontSize: 12, color: Colors.black54)),
                  ),
                if (child != null) ...[const SizedBox(height: 6), child!],
              ]),
            ),
          ),
        ]),
      );
}

class _KodKutusu extends StatelessWidget {
  const _KodKutusu(this.metin);
  final String metin;
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: const Color(0xFF1E2A38), borderRadius: BorderRadius.circular(10)),
        child: SelectableText(
          metin.isEmpty ? '(boş çıktı)' : metin,
          style: const TextStyle(fontFamily: 'monospace', fontSize: 11.5, color: Color(0xFFD6E4F0), height: 1.35),
        ),
      );
}

/// Cevabın altında küçük renkli açıklama satırı (biçim hatası, gizlilik düzeltmesi vb.)
class UyariSatiri extends StatelessWidget {
  const UyariSatiri({super.key, required this.metin, required this.ikon, required this.renk});
  final String metin;
  final IconData ikon;
  final Color renk;

  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(top: 8),
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(color: renk.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(10)),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(ikon, size: 18, color: renk),
          const SizedBox(width: 8),
          Expanded(child: Text(metin, style: TextStyle(fontSize: 13, color: renk.withValues(alpha: 0.9)))),
        ]),
      );
}
