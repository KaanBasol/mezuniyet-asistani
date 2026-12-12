// Asistan ekranı: her modelin sohbeti ayrı tutulur; model değiştirince ekran bozulmamalı.
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:mezuniyet_asistani/ekranlar/asistan.dart';
import 'package:mezuniyet_asistani/tema.dart';

void main() {
  testWidgets('Model değiştirince ayrı sohbet sayfası açılır', (tester) async {
    tester.view.physicalSize = const Size(375, 812);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(MaterialApp(
      theme: uygulamaTemasi(),
      home: const Scaffold(body: AsistanSekmesi(ogrenciId: 'S001')),
    ));
    expect(find.text('LFM3 modeline soru sorun'), findsOneWidget);

    // LFM3'e hazır soru gönder (test ortamında sunucu yok; bekleme durumunda kalır)
    await tester.tap(find.text('Mezun olabilir miyim?'));
    await tester.pump();
    expect(find.text('LFM3 (1)'), findsOneWidget);
    expect(tester.takeException(), isNull);

    // Gemma'ya geç: boş, kendi sayfası
    await tester.tap(find.text('Gemma 3'));
    await tester.pump();
    expect(find.text('Gemma 3 modeline soru sorun'), findsOneWidget);
    expect(tester.takeException(), isNull);

    // LFM3'e geri dön: soru hâlâ orada
    await tester.tap(find.text('LFM3 (1)'));
    await tester.pump();
    expect(find.text('Mezun olabilir miyim?'), findsWidgets);
    expect(tester.takeException(), isNull);

    // Cevap (test ortamında hata mesajı) gelince model düğmeleri yer değiştirmemeli
    await tester.pumpAndSettle();
    expect(find.text('Yeni sohbet'), findsOneWidget);
    await tester.tap(find.text('Qwen2.5'));
    await tester.pump();
    expect(find.text('Qwen2.5 modeline soru sorun'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
