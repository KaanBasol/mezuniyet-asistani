import 'package:material_ui/material_ui.dart';

import 'ekranlar/ana_sayfa.dart';
import 'tema.dart';

void main() => runApp(const Uygulama());

class Uygulama extends StatelessWidget {
  const Uygulama({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Mezuniyet Asistanı',
        debugShowCheckedModeBanner: false,
        theme: uygulamaTemasi(),
        home: const AnaSayfa(),
      );
}
