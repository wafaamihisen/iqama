import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// عنوان الخادم: محاكي أندرويد يصل إلى جهازك عبر 10.0.2.2
/// للتغيير: flutter run --dart-define=API_URL=http://192.168.1.10:8000
const String baseUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

class Api {
  static String? _access;
  static String? _refresh;

  static Future<void> load() async {
    final p = await SharedPreferences.getInstance();
    _access = p.getString('access');
    _refresh = p.getString('refresh');
  }

  static bool get loggedIn => _access != null;

  static Future<void> _save() async {
    final p = await SharedPreferences.getInstance();
    if (_access == null) {
      await p.remove('access');
      await p.remove('refresh');
    } else {
      await p.setString('access', _access!);
      if (_refresh != null) await p.setString('refresh', _refresh!);
    }
  }

  static Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (_access != null) 'Authorization': 'Bearer $_access',
      };

  static String _message(http.Response r) {
    try {
      final d = jsonDecode(utf8.decode(r.bodyBytes));
      if (d is Map && d['detail'] != null) return d['detail'].toString();
      if (d is Map && d.isNotEmpty) return '${d.values.first}';
    } catch (_) {}
    return 'خطأ في الاتصال (${r.statusCode})';
  }

  static Future<bool> _tryRefresh() async {
    if (_refresh == null) return false;
    final r = await http.post(Uri.parse('$baseUrl/api/auth/refresh/'),
        headers: {'Content-Type': 'application/json'}, body: jsonEncode({'refresh': _refresh}));
    if (r.statusCode != 200) {
      await logout();
      return false;
    }
    _access = jsonDecode(r.body)['access'];
    await _save();
    return true;
  }

  static Future<dynamic> request(String method, String path, {Object? body, bool retry = true}) async {
    final uri = Uri.parse('$baseUrl/api$path');
    final req = http.Request(method, uri)..headers.addAll(_headers);
    if (body != null) req.body = jsonEncode(body);
    final r = await http.Response.fromStream(await req.send());
    if (r.statusCode == 401 && retry && await _tryRefresh()) {
      return request(method, path, body: body, retry: false);
    }
    if (r.statusCode >= 400) throw ApiException(_message(r));
    if (r.body.isEmpty) return null;
    return jsonDecode(utf8.decode(r.bodyBytes));
  }

  static Future<dynamic> get(String path) => request('GET', path);
  static Future<dynamic> post(String path, [Object? body]) => request('POST', path, body: body ?? {});

  /// رفع ملف مع حقول نصية (صورة البلاغ أو صورة إنجاز المهمة)
  static Future<dynamic> upload(String path, File file, String field, [Map<String, String> fields = const {}]) async {
    final req = http.MultipartRequest('POST', Uri.parse('$baseUrl/api$path'))
      ..fields.addAll(fields)
      ..files.add(await http.MultipartFile.fromPath(field, file.path));
    if (_access != null) req.headers['Authorization'] = 'Bearer $_access';
    final r = await http.Response.fromStream(await req.send());
    if (r.statusCode >= 400) throw ApiException(_message(r));
    return jsonDecode(utf8.decode(r.bodyBytes));
  }

  static Future<Map<String, dynamic>> login(String username, String password) async {
    final r = await http.post(Uri.parse('$baseUrl/api/auth/login/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'username': username, 'password': password}));
    if (r.statusCode != 200) throw ApiException('اسم المستخدم أو كلمة المرور غير صحيحة.');
    final d = jsonDecode(r.body);
    _access = d['access'];
    _refresh = d['refresh'];
    await _save();
    return Map<String, dynamic>.from(await get('/auth/me/'));
  }

  static Future<void> logout() async {
    _access = null;
    _refresh = null;
    await _save();
  }
}

/// القائمة قد تأتي مقسمة صفحات {results: [...]} أو مصفوفة مباشرة
List<dynamic> results(dynamic data) => data is Map ? (data['results'] as List) : (data as List);
