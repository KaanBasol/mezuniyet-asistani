import 'dart:convert';

import 'package:http/http.dart' as http;

/// Bilgisayarda çalışan FastAPI sunucusuna bağlanır (api/main.py).
/// Android emülatöründe bilgisayar 10.0.2.2 adresindedir; gerçek telefonda
/// bilgisayarın Wi-Fi IP adresi yazılmalıdır (ör. http://192.168.1.20:8000).
class Api {
  Api(this.tabanAdres);
  String tabanAdres;

  Uri _u(String yol) => Uri.parse('$tabanAdres$yol');

  Future<dynamic> _al(String yol) async {
    final r = await http.get(_u(yol)).timeout(const Duration(seconds: 10));
    if (r.statusCode != 200) throw Exception('Sunucu hatası ${r.statusCode}');
    return jsonDecode(utf8.decode(r.bodyBytes));
  }

  Future<List<dynamic>> ogrenciler() async => await _al('/ogrenciler') as List;
  Future<List<dynamic>> modeller() async => await _al('/modeller') as List;
  Future<Map<String, dynamic>> mezuniyet(String id) async =>
      await _al('/ogrenciler/$id/mezuniyet') as Map<String, dynamic>;

  Future<Map<String, dynamic>> sor(String id, String soru, String model) async {
    final r = await http
        .post(_u('/sor'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'ogrenci_id': id, 'soru': soru, 'model': model}))
        .timeout(const Duration(seconds: 120));
    if (r.statusCode != 200) throw Exception('Sunucu hatası ${r.statusCode}');
    return jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>;
  }
}
