import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../domain/health.dart';

class HealthRepository {
  HealthRepository(this._api);
  final ApiClient _api;

  Future<Health> fetch() async =>
      Health.fromJson(await _api.getJson('/api/health/'));
}

final healthRepositoryProvider = Provider<HealthRepository>(
  (ref) => HealthRepository(ref.watch(apiClientProvider)),
);

final healthProvider = FutureProvider<Health>(
  (ref) => ref.watch(healthRepositoryProvider).fetch(),
);
