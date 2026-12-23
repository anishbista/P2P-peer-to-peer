import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

/// Override with: flutter run --dart-define=API_BASE_URL=http://HOST:8000
/// Default 10.0.2.2 is the host machine as seen from the Android emulator.
const apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

class ApiException implements Exception {
  ApiException(this.statusCode, this.body);
  final int statusCode;
  final String body;

  /// The backend's stable error code, e.g. `otp_invalid`, if it sent one.
  String? get code {
    try {
      final json = jsonDecode(body);
      return json is Map && json['code'] is String
          ? json['code'] as String
          : null;
    } on FormatException {
      return null;
    }
  }

  @override
  String toString() => 'ApiException($statusCode, $code)';
}

/// The only place that talks HTTP. Repositories use this; widgets never do.
class ApiClient {
  ApiClient({http.Client? client, this.baseUrl = apiBaseUrl})
    : _client = client ?? http.Client();

  static const _timeout = Duration(seconds: 30);

  final http.Client _client;
  final String baseUrl;

  /// Set after sign-in; sent with every request.
  String? authToken;

  Future<Map<String, dynamic>> getJson(String path) =>
      _send(http.Request('GET', _uri(path)));

  Future<Map<String, dynamic>> postJson(
    String path, [
    Map<String, dynamic> body = const {},
  ]) => _sendJson('POST', path, body);

  Future<Map<String, dynamic>> putJson(
    String path,
    Map<String, dynamic> body,
  ) => _sendJson('PUT', path, body);

  /// Uploads files given as {field name: file path}.
  Future<Map<String, dynamic>> postFiles(
    String path,
    Map<String, String> files,
  ) async {
    final request = http.MultipartRequest('POST', _uri(path));
    for (final MapEntry(:key, :value) in files.entries) {
      request.files.add(await http.MultipartFile.fromPath(key, value));
    }
    return _send(request);
  }

  Uri _uri(String path) => Uri.parse('$baseUrl$path');

  Future<Map<String, dynamic>> _sendJson(
    String method,
    String path,
    Map<String, dynamic> body,
  ) {
    final request = http.Request(method, _uri(path))
      ..headers['Content-Type'] = 'application/json'
      ..body = jsonEncode(body);
    return _send(request);
  }

  Future<Map<String, dynamic>> _send(http.BaseRequest request) async {
    if (authToken != null) {
      request.headers['Authorization'] = 'Token $authToken';
    }
    final response = await http.Response.fromStream(
      await _client.send(request).timeout(_timeout),
    ).timeout(_timeout);
    final body = utf8.decode(response.bodyBytes, allowMalformed: true);
    if (response.statusCode >= 400) {
      throw ApiException(response.statusCode, body);
    }
    return jsonDecode(body) as Map<String, dynamic>;
  }
}

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());
