import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/theme/look.dart';
import 'package:p2p_mobile/core/theme/tokens.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../features/loans/loans_test.dart' show FakeLoans;
import '../features/registration/fakes.dart';
import '../features/registration/registration_flow_test.dart'
    show openFromHome, pumpApp, tapText;

/// Contrast as in WCAG 2: 4.5 for text, 3 for large text and icons.
double contrast(Color a, Color b) {
  final [low, high] = [a.computeLuminance(), b.computeLuminance()]..sort();
  return (high + 0.05) / (low + 0.05);
}

void main() {
  Look lookOf(WidgetTester tester) =>
      Theme.of(tester.element(find.byType(Scaffold).first)).extension<Look>()!;

  for (final choice in AppLook.values) {
    test('${choice.name}: every text can be read', () {
      final look = Look.of(choice);
      for (final (front, back) in [
        (look.text, look.background),
        (look.muted, look.background),
        (look.muted, AppColors.surface),
        (look.link, look.background),
        (look.link, look.primarySoft),
        (look.text, look.primarySoft),
        (look.muted, look.primarySoft),
        (Colors.white, look.primary),
        (Colors.white, look.nightHigh),
        (Colors.white, look.cardHigh),
        (look.copper, look.night),
        (look.night, look.copper),
      ]) {
        expect(contrast(front, back), greaterThan(4.5), reason: '$front $back');
      }
      expect(contrast(look.borderStrong, AppColors.surface), greaterThan(2.6));
    });
  }

  testWidgets('the look changes at once and the phone remembers it', (
    tester,
  ) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true)),
      session: FakeSessionStore(token: 't'),
      loans: FakeLoans(),
    );
    expect(lookOf(tester).primary, Look.danphe.primary);
    await openFromHome(tester, 'Blue');
    expect(lookOf(tester).primary, Look.blue.primary);
    expect(find.text('Log out'), findsOneWidget); // still on the same page
    final saved = await SharedPreferences.getInstance();
    expect(saved.getString('look'), 'blue');
    await tapText(tester, 'Danphe');
    expect(lookOf(tester).primary, Look.danphe.primary);
  });

  for (final language in ['en', 'ne']) {
    testWidgets('blue fits a small phone with large text ($language)', (
      tester,
    ) async {
      final texts = lookupAppLocalizations(Locale(language));
      for (final page in [
        null,
        texts.myLoans,
        texts.myEarnings,
        texts.myRequests,
        texts.complaintsTitle,
        texts.changePasswordTitle,
      ]) {
        await pumpApp(
          tester,
          FakeRepository(approved(hasPassword: true)),
          session: FakeSessionStore(token: 't'),
          loans: FakeLoans(),
          language: language,
          look: 'blue',
          size: const Size(320, 568),
          textScale: 1.6,
        );
        expect(lookOf(tester).primary, Look.blue.primary);
        if (page != null) await openFromHome(tester, page, texts);
        expect(tester.takeException(), isNull, reason: '$page');
        await tester.pumpWidget(const SizedBox());
      }
    });
  }
}
