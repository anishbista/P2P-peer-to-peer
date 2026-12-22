import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/features/health/data/health_repository.dart';
import 'package:p2p_mobile/features/health/domain/health.dart';
import 'package:p2p_mobile/features/health/presentation/home_screen.dart';

Widget _app(Override override) => ProviderScope(
  overrides: [override],
  retry: (retryCount, error) => null, // Riverpod 3 retries failures by default
  child: const MaterialApp(home: HomeScreen()),
);

void main() {
  testWidgets('shows Completed when backend is healthy', (tester) async {
    await tester.pumpWidget(
      _app(
        healthProvider.overrideWith(
          (ref) async => const Health(status: 'ok', debug: true),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('P2P prototype'), findsOneWidget);
    expect(find.text('Completed'), findsOneWidget);
  });

  testWidgets('shows Failed when backend is unreachable', (tester) async {
    await tester.pumpWidget(
      _app(
        healthProvider.overrideWith((ref) async => throw Exception('offline')),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Failed'), findsOneWidget);
  });

  test('Health.fromJson parses the API shape', () {
    final h = Health.fromJson({'status': 'ok', 'debug': false});
    expect(h.isOk, isTrue);
  });
}
