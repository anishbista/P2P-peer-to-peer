import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../domain/figures.dart';

class FiguresRepository {
  FiguresRepository(this._api);
  final ApiClient _api;

  /// Needs no sign-in: everyone may see it.
  Future<PlatformFigures> figures() async =>
      PlatformFigures.fromJson(await _api.getJson('/api/platform-figures/'));
}

final figuresRepositoryProvider = Provider<FiguresRepository>(
  (ref) => FiguresRepository(ref.watch(apiClientProvider)),
);

final figuresProvider = FutureProvider.autoDispose<PlatformFigures>(
  (ref) => ref.watch(figuresRepositoryProvider).figures(),
  retry: (_, _) => null,
);
