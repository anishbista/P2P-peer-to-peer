import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../features/registration/fakes.dart';
import '../features/registration/registration_flow_test.dart' show pumpApp;
import 'package:p2p_mobile/features/registration/domain/registration.dart';

void main() {
  testWidgets('every kind of screen says Demo', (tester) async {
    for (final (registration, language) in [
      (null, null), // choose a language
      (null, 'en'), // sign in
      (registrationAt(RegistrationStep.income), 'en'),
      (registrationAt(RegistrationStep.done), 'en'),
      (approved(hasPassword: true), 'en'),
    ]) {
      await pumpApp(tester, FakeRepository(registration), language: language);
      expect(find.text('Demo'), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('the label is Nepali in the Nepali app', (tester) async {
    await pumpApp(tester, FakeRepository(), language: 'ne');
    expect(find.text('डेमो'), findsOneWidget);
  });

  testWidgets('the cap lifted scenario is named and fits a small phone', (
    tester,
  ) async {
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.income)),
      scenario: 'CAP_LIFTED',
      size: const Size(320, 568),
      textScale: 1.5,
    );
    expect(find.textContaining('Demo · Scenario: cap lifted'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
