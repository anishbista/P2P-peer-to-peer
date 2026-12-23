import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../registration/data/registration_controller.dart';
import '../domain/messages.dart';

/// One method per endpoint of /api/notifications/.
class MessagesRepository {
  MessagesRepository(this._api);
  final ApiClient _api;

  static const _path = '/api/notifications';

  Future<int> unread() async =>
      (await _api.getJson('$_path/'))['unread'] as int;

  Future<List<Message>> messages() async => [
    for (final item in (await _api.getJson('$_path/'))['results'] as List)
      Message.fromJson(item as Map<String, dynamic>),
  ];

  /// Everything up to this message was seen.
  Future<void> markRead(int upTo) =>
      _api.postJson('$_path/read/', {'up_to': upTo});
}

final messagesRepositoryProvider = Provider<MessagesRepository>(
  (ref) => MessagesRepository(ref.watch(apiClientProvider)),
);

/// How many are new, for the home screen.
final unreadProvider = FutureProvider.autoDispose<int>(
  (ref) => signedIn(ref, () => ref.read(messagesRepositoryProvider).unread()),
  retry: (_, _) => null,
);

/// Newest first. Reading the list marks it as read, but here the new ones
/// still count as new, so the user sees which they are.
final messagesProvider = FutureProvider.autoDispose<List<Message>>(
  (ref) => signedIn(ref, () async {
    final repository = ref.read(messagesRepositoryProvider);
    final messages = await repository.messages();
    if (messages.any((message) => !message.isRead)) {
      try {
        await repository.markRead(messages.first.id);
      } catch (_) {
        // They stay new, and the next visit tries again.
      }
    }
    return messages;
  }),
  retry: (_, _) => null,
);
