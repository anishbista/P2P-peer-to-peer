import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:p2p_mobile/core/api/api_client.dart';

void main() {
  /// Drops the first [drops] requests and records the key of each one.
  (ApiClient, List<String?>) client({int drops = 0}) {
    final keys = <String?>[];
    final api = ApiClient(
      client: MockClient((request) async {
        keys.add(request.headers['Idempotency-Key']);
        if (keys.length <= drops) throw http.ClientException('dropped');
        return http.Response('{"ok": true}', 200);
      }),
    );
    return (api, keys);
  }

  test('a dropped request is repeated once with the same key', () async {
    final (api, keys) = client(drops: 1);
    expect(await api.postJson('/x/', {}, true), {'ok': true});
    expect(keys, hasLength(2));
    expect(keys.first, matches(RegExp(r'^[0-9a-f]{32}$')));
    expect(keys.last, keys.first);
  });

  test('it gives up after the second drop', () async {
    final (api, keys) = client(drops: 5);
    await expectLater(
      api.postJson('/x/', {}, true),
      throwsA(isA<http.ClientException>()),
    );
    expect(keys, hasLength(2));
  });

  test('each action gets its own key', () async {
    final (api, keys) = client();
    await api.postJson('/x/', {}, true);
    await api.postJson('/x/', {}, true);
    expect(keys.toSet(), hasLength(2));
  });

  test('other requests are never repeated', () async {
    final (api, keys) = client(drops: 1);
    await expectLater(
      api.postJson('/login/'),
      throwsA(isA<http.ClientException>()),
    );
    expect(keys, [null]);
  });

  test('a form sends its text and every file, also when repeated', () async {
    final folder = Directory.systemTemp.createTempSync();
    addTearDown(() => folder.deleteSync(recursive: true));
    final files = [
      for (final name in ['a.pdf', 'b.pdf'])
        (File('${folder.path}/$name')..writeAsStringSync('body of $name')).path,
    ];
    final bodies = <String>[];
    final api = ApiClient(
      client: MockClient((request) async {
        bodies.add(request.body);
        if (bodies.length == 1) throw http.ClientException('dropped');
        return http.Response('{}', 200);
      }),
    );
    await api.postForm(
      '/x/',
      {'text': 'Savings'},
      filesAs: 'files',
      filePaths: files,
    );
    expect(bodies, hasLength(2));
    expect(bodies.last, contains('Savings'));
    expect(bodies.last, contains('body of a.pdf'));
    expect(bodies.last, contains('body of b.pdf'));
    expect('name="files"'.allMatches(bodies.last), hasLength(2));
  });
}
