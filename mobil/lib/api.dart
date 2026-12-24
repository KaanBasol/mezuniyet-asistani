import 'dart:convert';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:http/http.dart' as http;

/// Bilgisayarda çalışan FastAPI sunucusuna bağlanır (api/main.py).
///
/// * Uygulama sunucunun kendisinden açıldıysa (telefon tarayıcısında http://IP:8000) aynı adres kullanılır.
/// * Geliştirme sırasında tarayıcıda: http://localhost:8000
/// * Android emülatöründe bilgisayar 10.0.2.2 adresindedir; gerçek telefonda ayarlardan IP girilir.
class Api {
  Api(this.tabanAdres);
  String tabanAdres;

  static String varsayilanAdres() {
    if (kIsWeb) {
      final b = Uri.base;
      return b.path.startsWith('/app') ? b.origin : 'http://localhost:8000';
    }
    return 'http://10.0.2.2:8000';
  }

  Uri _u(String yol) => Uri.parse('$tabanAdres$yol');

  dynamic _coz(http.Response r) {
    final govde = utf8.decode(r.bodyBytes);
    if (r.statusCode >= 400) {
      String mesaj = 'Sunucu hatası ${r.statusCode}';
      try {
        final d = jsonDecode(govde)['detail'];
        if (d is String) mesaj = d;
      } catch (_) {}
      throw ApiHatasi(mesaj);
    }
    return jsonDecode(govde);
  }

  Future<dynamic> _al(String yol) async =>
      _coz(await http.get(_u(yol)).timeout(const Duration(seconds: 15)));

  Future<dynamic> _gonder(String yol, Object govde, {Duration sure = const Duration(seconds: 15)}) async =>
      _coz(await http
          .post(_u(yol), headers: {'Content-Type': 'application/json'}, body: jsonEncode(govde))
          .timeout(sure));

  Future<bool> saglik() async {
    try {
      await _al('/saglik');
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<List<dynamic>> ogrenciler() async => await _al('/ogrenciler') as List;
  Future<Map<String, dynamic>> ogrenci(String id) async => await _al('/ogrenciler/$id') as Map<String, dynamic>;
  Future<Map<String, dynamic>> mezuniyet(String id) async =>
      await _al('/ogrenciler/$id/mezuniyet') as Map<String, dynamic>;
  Future<Map<String, dynamic>> basarisiz(String id) async =>
      await _al('/ogrenciler/$id/basarisiz-dersler') as Map<String, dynamic>;
  Future<List<dynamic>> donemler(String id) async => await _al('/ogrenciler/$id/donemler') as List;
  Future<List<dynamic>> mufredat() async => await _al('/mufredat') as List;
  Future<Map<String, dynamic>> sonuclar() async => await _al('/sonuclar') as Map<String, dynamic>;
  Future<List<dynamic>> ornekTranskriptler() async => await _al('/ornek-transkriptler') as List;

  Future<Map<String, dynamic>> dersPlani(String id, List<String> kodlar) async =>
      await _gonder('/ogrenciler/$id/ders-plani', {'ders_kodlari': kodlar}) as Map<String, dynamic>;

  Future<Map<String, dynamic>> transkriptYukle(Map<String, dynamic> transkript) async =>
      await _gonder('/transkript', transkript) as Map<String, dynamic>;

  Future<Map<String, dynamic>> sor(String id, String soru, String model) async =>
      await _gonder('/sor', {'ogrenci_id': id, 'soru': soru, 'model': model},
          sure: const Duration(seconds: 180)) as Map<String, dynamic>;
}

class ApiHatasi implements Exception {
  ApiHatasi(this.mesaj);
  final String mesaj;
  @override
  String toString() => mesaj;
}

final api = Api(Api.varsayilanAdres());
