import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../registration/data/registration_controller.dart';
import '../domain/complaints.dart';

/// One method per endpoint of /api/complaints/.
class ComplaintsRepository {
  ComplaintsRepository(this._api);
  final ApiClient _api;

  Future<List<Complaint>> complaints() async => [
    for (final item
        in (await _api.getJson('/api/complaints/'))['results'] as List)
      Complaint.fromJson(item as Map<String, dynamic>),
  ];

  Future<Complaint> complaint(String id) async =>
      Complaint.fromJson(await _api.getJson('/api/complaints/$id/'));

  Future<Complaint> send(ComplaintTopic topic, String text) async =>
      Complaint.fromJson(
        await _api.postJson('/api/complaints/', {
          'topic': topic.key,
          'text': text,
        }, true),
      );
}

final complaintsRepositoryProvider = Provider<ComplaintsRepository>(
  (ref) => ComplaintsRepository(ref.watch(apiClientProvider)),
);

Future<T> _ask<T>(Ref ref, Future<T> Function(ComplaintsRepository) call) =>
    signedIn(ref, () => call(ref.read(complaintsRepositoryProvider)));

/// Mine, newest first.
final complaintsProvider = FutureProvider.autoDispose<List<Complaint>>(
  (ref) => _ask(ref, (all) => all.complaints()),
  retry: (_, _) => null,
);

final complaintProvider = FutureProvider.autoDispose.family<Complaint, String>(
  (ref, id) => _ask(ref, (all) => all.complaint(id)),
  retry: (_, _) => null,
);

typedef SendComplaint =
    Future<Complaint> Function(ComplaintTopic topic, String text);

/// Sends one, and reads the list again.
final sendComplaintProvider = Provider<SendComplaint>(
  (ref) => (topic, text) async {
    final sent = await _ask(ref, (all) => all.send(topic, text));
    ref.invalidate(complaintsProvider);
    return sent;
  },
);
