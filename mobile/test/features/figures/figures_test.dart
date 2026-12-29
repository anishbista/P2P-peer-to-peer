import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/features/figures/data/figures_repository.dart';
import 'package:p2p_mobile/features/figures/domain/figures.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../market/market_test.dart' show FakeMarket;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show openFromHome, pumpApp, tapText;

final l10n = AppLocalizationsEn();

const row = {
  'as_of': '2027-07-24',
  'loans': 2,
  'lent': '300000.00',
  'running': 1,
  'still_out': '75925.71',
  'late_loans': 1,
  'late_out': '75925.71',
  'late_pct': '100.0',
  'defaulted_loans': 1,
  'written_off_loans': 0,
  'lost': '0.00',
  'lost_pct': '0.0',
};
final some = PlatformFigures.fromJson({
  'now': row,
  'default_after_days': 90,
  'months': [
    {...row, 'month': '2027-06-01', 'as_of': '2027-06-24', 'late_pct': null},
  ],
});

class FakeFigures implements FiguresRepository {
  FakeFigures([PlatformFigures? shown]) : shown = shown ?? some;
  final PlatformFigures shown;

  @override
  Future<PlatformFigures> figures() async => shown;
}

void main() {
  testWidgets('everyone can see them before signing in', (tester) async {
    await pumpApp(tester, FakeRepository(), figures: FakeFigures());
    await tapText(tester, l10n.figuresTitle);
    expect(find.text(l10n.figuresRisk), findsOneWidget);
    expect(find.text('NPR 75,925.71 (100.0%)'), findsOneWidget);
    expect(find.text('More than 90 days late'), findsOneWidget);
    expect(find.text('NPR 0.00 (0.0%)'), findsOneWidget);
    expect(
      find.textContaining('In late loans: NPR 75,925.71\n'),
      findsOneWidget,
    );
    await tapText(tester, 'Back');
    expect(find.text(l10n.phoneTitle), findsOneWidget);
  });

  testWidgets('a lender finds them beside the loans', (tester) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      market: FakeMarket(),
      figures: FakeFigures(),
      size: const Size(800, 3200),
    );
    await openFromHome(tester, l10n.findLoans);
    await tapText(tester, l10n.figuresTitle);
    expect(find.text(l10n.figuresLosses), findsOneWidget);
  });

  testWidgets('no loans yet, on a small phone in Nepali', (tester) async {
    final ne = AppLocalizationsNe();
    for (final shown in [
      some,
      PlatformFigures(
        now: Figures.fromJson({
          ...row,
          'loans': 0,
          'late_pct': null,
          'lost_pct': null,
        }),
        defaultAfterDays: 90,
      ),
    ]) {
      await pumpApp(
        tester,
        FakeRepository(),
        language: 'ne',
        figures: FakeFigures(shown),
        size: const Size(320, 568),
        textScale: 1.5,
      );
      final link = find.text(ne.figuresTitle);
      await tester.ensureVisible(link);
      await tester.pumpAndSettle();
      await tester.tap(link);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(
        find.text(ne.figuresNoLoans),
        shown.now.loans == 0 ? findsOneWidget : findsNothing,
      );
      await tester.pumpWidget(const SizedBox());
    }
  });
}
