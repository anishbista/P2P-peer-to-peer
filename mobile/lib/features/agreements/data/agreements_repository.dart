import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../market/data/market_repository.dart';
import '../../registration/data/registration_controller.dart';
import '../../requests/data/requests_repository.dart';
import '../domain/agreement.dart';

/// One method per endpoint of /api/agreements/.
class AgreementsRepository {
  AgreementsRepository(this._api);
  final ApiClient _api;

  Future<Agreement> agreement(String id) async =>
      Agreement.fromJson(await _api.getJson('/api/agreements/$id/'));

  Future<Uint8List> file(String id) =>
      _api.getBytes('/api/agreements/$id/file/');

  Future<void> sendCode(String id) =>
      _api.postJson('/api/agreements/$id/code/');

  /// Safe to repeat: the server signs only once.
  Future<Agreement> sign(Agreement agreement, String code) async =>
      Agreement.fromJson(
        await _api.postJson('/api/agreements/${agreement.id}/sign/', {
          'code': code,
          'fingerprint': agreement.fingerprint,
          'has_read': true,
        }),
      );
}

final agreementsRepositoryProvider = Provider<AgreementsRepository>(
  (ref) => AgreementsRepository(ref.watch(apiClientProvider)),
);

Future<T> _ask<T>(Ref ref, Future<T> Function(AgreementsRepository) call) =>
    signedIn(ref, () => call(ref.read(agreementsRepositoryProvider)));

final agreementActionsProvider = Provider<AgreementActions>(
  AgreementActions.new,
);

class AgreementActions {
  AgreementActions(this._ref);
  final Ref _ref;

  Future<void> sendCode(String id) =>
      _ask(_ref, (repository) => repository.sendCode(id));

  Future<Agreement> sign(Agreement agreement, String code) async {
    final signed = await _ask(
      _ref,
      (repository) => repository.sign(agreement, code),
    );
    // The last signature moves the loan.
    _ref
      ..invalidate(myRequestsProvider)
      ..invalidate(pledgesProvider);
    return signed;
  }
}

final agreementProvider = FutureProvider.autoDispose.family<Agreement, String>(
  (ref, id) => _ask(ref, (repository) => repository.agreement(id)),
  retry: (_, _) => null,
);

final agreementFileProvider = FutureProvider.autoDispose
    .family<Uint8List, String>(
      (ref, id) => _ask(ref, (repository) => repository.file(id)),
      retry: (_, _) => null,
    );
