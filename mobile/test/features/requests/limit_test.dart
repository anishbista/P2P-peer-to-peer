import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/market/domain/market.dart';
import 'package:p2p_mobile/features/requests/domain/my_limit.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show isEnabled, pumpApp, tapText;
import 'requests_test.dart' show FakeRequests;

final l10n = AppLocalizationsEn();

MyLimit limitOf(
  LimitOutcome outcome, {
  String? most = '295000.00',
  int? score = 790,
  String grade = 'A',
  List<Reason> reasons = const [],
}) => MyLimit(
  outcome: outcome,
  minAmount: '10000.00',
  maxAmount: most,
  termMonths: 12,
  monthlyRoom: '26000.00',
  score: score,
  bestScore: 960,
  grade: grade,
  strengths: const [
    Strength(code: 'R22', name: 'Pays on time', level: Level.strong),
    Strength(code: 'R24', name: 'Saves regularly', level: Level.weak),
  ],
  reasons: reasons,
  checkedOn: DateTime(2026, 12, 27),
  validUntil: DateTime(2027, 1, 26),
);

void main() {
  Future<FakeRequests> home(
    WidgetTester tester, {
    MyLimit? limit,
    Set<String> roles = const {'Borrower'},
    String language = 'en',
    Size size = const Size(800, 2400),
    double textScale = 1,
  }) async {
    final requests = FakeRequests()..limit = limit;
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: roles)),
      session: FakeSessionStore(token: 't'),
      requests: requests,
      language: language,
      size: size,
      textScale: textScale,
    );
    return requests;
  }

  test('reads what the server sends', () {
    final limit = MyLimit.fromJson({
      'outcome': 'NOT_NOW',
      'min_amount': '10000.00',
      'max_amount': null,
      'term_months': 12,
      'monthly_room': null,
      'score': null,
      'best_score': 960,
      'grade': 'NEW',
      'strengths': [
        {'code': 'R22', 'name': 'Pays on time', 'level': 'UNKNOWN'},
      ],
      'reasons': [
        {
          'code': 'R04',
          'text': 'x',
          'limits': ['721'],
          'unknown': false,
        },
      ],
      'checked_on': '2026-12-27',
      'valid_until': '2027-01-26',
    });
    expect(limit.outcome, LimitOutcome.notNow);
    expect((limit.maxAmount, limit.score), (null, null));
    expect(limit.reasons.single.limits, ['721']);
  });

  testWidgets('nothing is checked before the user agrees', (tester) async {
    final requests = await home(tester);
    requests.limitAfterCheck = limitOf(LimitOutcome.ready);
    await tapText(tester, l10n.myLimitCheck);
    expect(isEnabled(tester, l10n.myLimitCheck), isFalse);
    expect(requests.sent, isEmpty);

    await tapText(tester, l10n.myLimitConsent);
    await tapText(tester, l10n.myLimitCheck);
    expect(requests.sent, ['check limit']);
    // The home screen shows the most; the page behind it shows the rest.
    expect(find.text(l10n.limitUpTo('NPR 295,000')), findsOneWidget);
    expect(find.text(l10n.limitNote), findsOneWidget);
    await tapText(tester, l10n.seeDetails);
    expect(find.text('NPR 10,000 to NPR 295,000'), findsOneWidget);
    expect(find.text('790 of 960'), findsOneWidget);
    expect(find.text('NPR 26,000'), findsOneWidget);
    expect(find.text('What helps you: Pays on time'), findsOneWidget);
    expect(find.text('Can be better: Saves regularly'), findsOneWidget);
    expect(find.textContaining('not a promise'), findsOneWidget);

    await tapText(tester, l10n.myLimitAsk);
    expect(find.text('Amount (NPR)'), findsOneWidget);
  });

  testWidgets('a service that is down shows on the page', (tester) async {
    final requests = await home(tester);
    requests.error = ApiException(503, '{"code":"provider_unavailable"}');
    await tapText(tester, l10n.myLimitCheck);
    await tapText(tester, l10n.myLimitConsent);
    await tapText(tester, l10n.myLimitCheck);
    expect(find.byIcon(Icons.error_outline), findsOneWidget);
    expect(isEnabled(tester, l10n.myLimitCheck), isTrue);
  });

  testWidgets('a score that is too low: the reason, no limit, no grade', (
    tester,
  ) async {
    await home(
      tester,
      limit: limitOf(
        LimitOutcome.notNow,
        most: null,
        score: 610,
        grade: 'B',
        reasons: const [
          Reason(code: 'R04', text: 'x', limits: ['721']),
        ],
      ),
    );
    await tapText(tester, l10n.seeDetails);
    expect(find.text(l10n.myLimitNotNow), findsOneWidget);
    expect(find.text(l10n.reasonR04), findsOneWidget);
    expect(find.text('610 of 960'), findsOneWidget);
    expect(find.text('721'), findsOneWidget);
    expect(find.text(l10n.myLimitTips), findsOneWidget);
    expect(find.text(l10n.gradeLabel), findsNothing);
    expect(find.text(l10n.myLimitAsk), findsNothing);
    expect(find.textContaining('not a promise'), findsNothing);
  });

  testWidgets('without credit history our team checks', (tester) async {
    await home(
      tester,
      limit: limitOf(
        LimitOutcome.teamChecks,
        most: '50000.00',
        score: null,
        grade: 'NEW',
      ),
    );
    await tapText(tester, l10n.seeDetails);
    expect(find.text('NPR 10,000 to NPR 50,000'), findsOneWidget);
    expect(find.text(l10n.myLimitTeam), findsOneWidget);
    expect(find.text(l10n.gradeNoHistory), findsOneWidget);
    expect(find.text('NEW'), findsNothing);
  });

  testWidgets('a lender has no such card', (tester) async {
    await home(tester, roles: {'Lender'});
    expect(find.text(l10n.myLimitTitle), findsNothing);
  });

  for (final language in ['en', 'ne']) {
    testWidgets('fits a small phone with large text ($language)', (
      tester,
    ) async {
      await home(
        tester,
        limit: limitOf(LimitOutcome.ready),
        language: language,
        size: const Size(320, 640),
        textScale: 1.6,
      );
      expect(tester.takeException(), isNull);
      final texts = lookupAppLocalizations(Locale(language));
      await tester.ensureVisible(find.text(texts.seeDetails));
      await tester.pumpAndSettle();
      await tapText(tester, texts.seeDetails);
      expect(find.text(texts.myLimitAgain), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
