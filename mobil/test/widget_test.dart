// Uygulamanın açıldığını doğrulayan basit test. Sunucuya bağlanılamadığında
// ekranın çökmeden hata mesajı göstermesi beklenir.
import 'package:flutter_test/flutter_test.dart';

import 'package:mezuniyet_asistani/main.dart';

void main() {
  testWidgets('Ana ekran açılır', (WidgetTester tester) async {
    await tester.pumpWidget(const Uygulama());
    expect(find.text('Mezuniyet Asistanı'), findsOneWidget);
    expect(find.text('Transkript yükle'), findsOneWidget);
  });
}
