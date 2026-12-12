import 'package:material_ui/material_ui.dart';

/// Uygulamanın renkleri ve ortak görünümü.
class Renk {
  static const ana = Color(0xFF1F4E79); // lacivert
  static const basarili = Color(0xFF2E7D32);
  static const kosullu = Color(0xFFEF8F00);
  static const basarisiz = Color(0xFFC62828);
  static const zemin = Color(0xFFF4F6FA);

  static Color notRengi(String? durum) => switch (durum) {
        'Başarılı' => basarili,
        'Koşullu başarılı' => kosullu,
        _ => basarisiz,
      };

  static Color ganoRengi(num? g) {
    if (g == null) return Colors.grey;
    if (g >= 3.0) return basarili;
    if (g >= 2.0) return ana;
    return basarisiz;
  }
}

ThemeData uygulamaTemasi() {
  final renkler = ColorScheme.fromSeed(seedColor: Renk.ana, surface: Colors.white);
  return ThemeData(
    useMaterial3: true,
    colorScheme: renkler,
    scaffoldBackgroundColor: Renk.zemin,
    appBarTheme: const AppBarTheme(
      backgroundColor: Renk.ana,
      foregroundColor: Colors.white,
      centerTitle: false,
      elevation: 0,
    ),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: Colors.grey.shade200),
      ),
    ),
    chipTheme: const ChipThemeData(side: BorderSide.none),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(28), borderSide: BorderSide.none),
      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
    ),
  );
}
