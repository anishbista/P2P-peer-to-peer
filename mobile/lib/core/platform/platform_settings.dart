import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_client.dart';

/// Mirrors the part of `Settings` in docs/openapi.yaml that the app uses.
class PlatformSettings {
  const PlatformSettings({required this.activeScenario, this.today});

  factory PlatformSettings.fromJson(Map<String, dynamic> json) =>
      PlatformSettings(
        activeScenario: json['active_scenario'] as String,
        today: switch (json['today']) {
          final String day => DateTime.parse(day),
          _ => null,
        },
      );

  final String activeScenario;

  /// The platform's date, never the phone's: the demo clock can move it.
  /// Null when the server is older than this app.
  final DateTime? today;

  /// The demo scenario with rates above today's legal limit.
  bool get isCapLifted => activeScenario == 'CAP_LIFTED';
}

class PlatformSettingsRepository {
  PlatformSettingsRepository(this._api);
  final ApiClient _api;

  Future<PlatformSettings> fetch() async =>
      PlatformSettings.fromJson(await _api.getJson('/api/settings/'));
}

final platformSettingsRepositoryProvider = Provider<PlatformSettingsRepository>(
  (ref) => PlatformSettingsRepository(ref.watch(apiClientProvider)),
);

final platformSettingsProvider = FutureProvider<PlatformSettings>(
  (ref) => ref.watch(platformSettingsRepositoryProvider).fetch(),
  // Asked again whenever the app comes back to the front.
  retry: (_, _) => null,
);
