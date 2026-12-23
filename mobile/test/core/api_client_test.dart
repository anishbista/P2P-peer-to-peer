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
}
