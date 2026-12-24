import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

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
  static const _uploadTimeout = Duration(minutes: 2);

  final http.Client _client;
  final String baseUrl;

  /// Set after sign-in; sent with every request.
  String? authToken;

  Future<Map<String, dynamic>> getJson(String path) =>
      _send(http.Request('GET', _uri(path)));

  /// A file, such as a PDF.
  Future<Uint8List> getBytes(String path) =>
      _bytes(http.Request('GET', _uri(path)), _uploadTimeout);

  /// With [once], the server does the work a single time even if the request
  /// has to be repeated. Only for endpoints that list an Idempotency-Key.
  Future<Map<String, dynamic>> postJson(
    String path, [
    Map<String, dynamic> body = const {},
    bool once = false,
  ]) => once
      ? _sendOnce(() => _jsonRequest('POST', path, body))
      : _send(_jsonRequest('POST', path, body));

  Future<Map<String, dynamic>> putJson(
    String path,
    Map<String, dynamic> body,
  ) => _send(_jsonRequest('PUT', path, body));

  /// Uploads files given as {field name: file path}.
  Future<Map<String, dynamic>> postFiles(
    String path,
    Map<String, String> files,
  ) => _sendOnce(() async {
    final request = http.MultipartRequest('POST', _uri(path));
    for (final MapEntry(:key, :value) in files.entries) {
      request.files.add(await http.MultipartFile.fromPath(key, value));
    }
    return request;
  });

  /// Sends text together with any number of files, all under the name [filesAs].
  Future<Map<String, dynamic>> postForm(
    String path,
    Map<String, String> fields, {
    required String filesAs,
    required List<String> filePaths,
  }) => _sendOnce(() async {
    final request = http.MultipartRequest('POST', _uri(path))
      ..fields.addAll(fields);
    for (final file in filePaths) {
      request.files.add(await http.MultipartFile.fromPath(filesAs, file));
    }
    return request;
  }, timeout: _uploadTimeout);

  Uri _uri(String path) => Uri.parse('$baseUrl$path');

  http.Request _jsonRequest(
    String method,
    String path,
    Map<String, dynamic> body,
  ) => http.Request(method, _uri(path))
    ..headers['Content-Type'] = 'application/json'
    ..body = jsonEncode(body);

  /// Repeats the request once, with the same key, if the connection drops:
  /// the first one may have arrived even though its answer did not.
  Future<Map<String, dynamic>> _sendOnce(
    FutureOr<http.BaseRequest> Function() build, {
    Duration timeout = _timeout,
  }) async {
    final key = _newKey();
    Future<Map<String, dynamic>> attempt() async =>
        _send((await build())..headers['Idempotency-Key'] = key, timeout);
    try {
      return await attempt();
    } on SocketException {
      return attempt();
    } on http.ClientException {
      return attempt();
    }
  }

  static String _newKey() {
    final random = Random.secure();
    return List.generate(
      16,
      (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
    ).join();
  }

  Future<Map<String, dynamic>> _send(
    http.BaseRequest request, [
    Duration timeout = _timeout,
  ]) async =>
      jsonDecode(_text(await _bytes(request, timeout))) as Map<String, dynamic>;

  static String _text(List<int> bytes) =>
      utf8.decode(bytes, allowMalformed: true);

  Future<Uint8List> _bytes(http.BaseRequest request, Duration timeout) async {
    if (authToken != null) {
      request.headers['Authorization'] = 'Token $authToken';
    }
    final response = await http.Response.fromStream(
      await _client.send(request).timeout(timeout),
    ).timeout(timeout);
    if (response.statusCode >= 400) {
      throw ApiException(response.statusCode, _text(response.bodyBytes));
    }
    return response.bodyBytes;
  }
}

final apiClientProvider = Provider<ApiClient>((ref) => ApiClient());
