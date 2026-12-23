import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/requests/data/requests_repository.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/features/requests/presentation/labels.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show choose, fill, isEnabled, pumpApp, tapText;

final l10n = AppLocalizationsEn();

BorrowRequest borrow(
  BorrowStatus status, {
  List<Reason> reasons = const [],
  String? approvedLimit,
  bool canCancel = true,
}) => BorrowRequest(
  id: 'b1',
  amount: '200000.00',
  askedOn: DateTime(2026, 12, 23),
  reasons: reasons,
  canCancel: canCancel,
  status: status,
  termMonths: 12,
  purpose: 'Home repair',
  fee: '4000.00',
  ratePct: '10.00',
  monthlyAmount: '17583.18',
  totalInterest: '10998.16',
  grade: 'A',
  approvedLimit: approvedLimit,
);

LendRequest lend(LendStatus status, {List<Reason> reasons = const []}) =>
    LendRequest(
      id: 'l1',
      amount: '100000.00',
      askedOn: DateTime(2026, 12, 22),
      reasons: reasons,
      canCancel: true,
      status: status,
      lowestGrade: 'B',
      longestTermMonths: 24,
      openUntil: status == LendStatus.open ? DateTime(2027, 1, 21) : null,
    );

/// Answers with what the test put in; records what the app sent.
class FakeRequests implements RequestsRepository {
  MyRequest? answer;
  List<MyRequest> mine = [];
  bool canAsk = true;
  Object? error;
  final sent = <String>[];
  Map<String, dynamic>? body;

  T _do<T>(String name, T value) {
    sent.add(name);
    if (error != null) throw error!;
    return value;
  }

  @override
  Future<BorrowLimits> borrowLimits() async => _do(
    'limits',
    BorrowLimits(
      minAmount: '10000.00',
      maxAmount: '500000.00',
      minTermMonths: 3,
      maxTermMonths: 36,
      canAsk: canAsk,
    ),
  );

  @override
  Future<LendLimits> lendLimits() async => _do(
    'limits',
    const LendLimits(
      minAmount: '1000.00',
      maxAmount: '1000000.00',
      minTermMonths: 3,
      maxTermMonths: 36,
      openDays: 30,
    ),
  );

  @override
  Future<LoanPreview> preview(BorrowDraft draft) async => _do(
    'preview',
    LoanPreview(
      amount: draft.amount,
      termMonths: draft.termMonths,
      ratePct: '10.00',
      monthlyAmount: '17583.18',
      totalInterest: '10998.16',
      feePct: '2.00',
      fee: '4000.00',
    ),
  );

  @override
  Future<BorrowRequest> askToBorrow(BorrowDraft draft) async {
    body = draft.toJson();
    return _do('borrow', answer! as BorrowRequest);
  }

  @override
  Future<LendRequest> askToLend(LendDraft draft) async {
    body = draft.toJson();
    return _do('lend', answer! as LendRequest);
  }

  @override
  Future<List<BorrowRequest>> borrowRequests() async =>
      _do('list', mine.whereType<BorrowRequest>().toList());

  @override
  Future<List<LendRequest>> lendRequests() async =>
      _do('list', mine.whereType<LendRequest>().toList());

  @override
  Future<MyRequest> cancel(MyRequest request) async => _do('cancel', answer!);

  @override
  Future<MyRequest> retry(MyRequest request) async => _do('retry', answer!);
}

void main() {
  Future<FakeRequests> open(
    WidgetTester tester, {
    String? page,
    FakeRequests? requests,
    Set<String> roles = const {'Borrower', 'Lender'},
  }) async {
    final fake = requests ?? FakeRequests();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: roles)),
      session: FakeSessionStore(token: 't'),
      requests: fake,
    );
    if (page != null) await tapText(tester, page);
    return fake;
  }

  Future<void> fillBorrow(
    WidgetTester tester, {
    String amount = '200000',
  }) async {
    await fill(tester, 'Amount (NPR)', amount);
    await fill(tester, 'Length in months', '12');
    await fill(tester, 'What is the loan for?', 'Home repair');
  }

  testWidgets('borrow: form, cost, then the answer', (tester) async {
    final requests = await open(tester, page: 'Borrow');
    expect(find.text('Between NPR 10,000 and NPR 500,000'), findsOneWidget);
    await fillBorrow(tester);
    expect(isEnabled(tester, 'See what it costs'), isFalse);
    await tapText(tester, l10n.borrowConsent);
    await tapText(tester, 'See what it costs');

    expect(find.text('NPR 17,583.18'), findsOneWidget);
    expect(find.text('NPR 4,000.00'), findsOneWidget);
    expect(find.text('10%'), findsOneWidget);
    expect(requests.sent, isNot(contains('borrow')));

    // Back to the form keeps what was typed.
    await tapText(tester, 'Change it');
    expect(find.text('Home repair'), findsOneWidget);
    await tapText(tester, 'See what it costs');

    requests.answer = borrow(BorrowStatus.listed, approvedLimit: '295000.00');
    await tapText(tester, 'Send request');
    expect(find.text('Approved'), findsOneWidget);
    expect(find.text('You can borrow up to NPR 295,000.'), findsOneWidget);
    expect(requests.body, {
      'amount': '200000',
      'term_months': 12,
      'purpose': 'Home repair',
      'consent': true,
    });
    await tapText(tester, 'Back');
    expect(find.text('Hello, Sita'), findsOneWidget);
  });

  testWidgets('borrow: limits are shown before anything is sent', (
    tester,
  ) async {
    final requests = await open(tester, page: 'Borrow');
    await tapText(tester, l10n.borrowConsent);
    await fillBorrow(tester, amount: '500000.01');
    await fill(tester, 'Length in months', '37');
    await tapText(tester, 'See what it costs');
    expect(requests.sent, ['limits']);
    expect(find.text('What it costs'), findsNothing);
  });

  testWidgets('borrow: an open request comes first', (tester) async {
    await open(
      tester,
      page: 'Borrow',
      requests: FakeRequests()..canAsk = false,
    );
    expect(find.text(l10n.errorTooManyRequests), findsOneWidget);
    await tapText(tester, 'See my requests');
    expect(find.text('You have no requests yet.'), findsOneWidget);
  });

  testWidgets('a declined request shows every reason', (tester) async {
    final requests = FakeRequests()
      ..mine = [
        borrow(
          BorrowStatus.declined,
          canCancel: false,
          reasons: const [
            Reason(code: 'R04', text: 'x', limits: ['721']),
            Reason(code: 'R13', text: 'x', limits: ['40']),
            Reason(code: 'R99', text: 'A rule this app does not know.'),
            Reason(code: 'R10', text: 'x', limits: ['20,000'], unknown: true),
          ],
        ),
      ];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'Borrow request');
    expect(find.text(l10n.reasonR04), findsOneWidget);
    expect(find.text(l10n.reasonR13('40')), findsOneWidget);
    expect(find.text('A rule this app does not know.'), findsOneWidget);
    expect(find.text(l10n.reasonUnknown), findsOneWidget);
    expect(find.text('Cancel request'), findsNothing);
    expect(find.textContaining('You can borrow up to'), findsNothing);
  });

  testWidgets('lend: no money moves, and staff may look at it', (tester) async {
    final requests = await open(tester, page: 'Lend');
    expect(find.textContaining('No money moves now.'), findsOneWidget);
    expect(find.textContaining('you can lose your money'), findsOneWidget);
    // More than the limit may be sent; the server says no with a reason.
    await fill(tester, 'Amount (NPR)', '1200000');
    await choose(tester, 'Lowest grade you accept', 'B or better: good');
    await fill(tester, 'Longest loan you accept, in months', '24');
    await tapText(tester, l10n.lendConsent);
    requests.answer = lend(
      LendStatus.inReview,
      reasons: const [
        Reason(code: 'L3', text: 'x', limits: ['300,000']),
      ],
    );
    await tapText(tester, 'Send request');
    expect(find.text('Our team is checking your request'), findsOneWidget);
    expect(find.text(l10n.reasonL3('300,000')), findsOneWidget);
    expect(requests.body, {
      'amount': '1200000',
      'lowest_grade': 'B',
      'longest_term_months': 24,
      'consent': true,
    });
  });

  testWidgets('my requests: newest first, and cancel asks again', (
    tester,
  ) async {
    final requests = FakeRequests()
      ..mine = [lend(LendStatus.open), borrow(BorrowStatus.inReview)];
    await open(tester, page: 'My requests', requests: requests);
    expect(
      tester.getTopLeft(find.text('Borrow request')).dy,
      lessThan(tester.getTopLeft(find.text('Lend request')).dy),
    );
    expect(find.text('Being checked'), findsOneWidget);
    expect(find.text('23 Dec 2026 (8 Poush 2083 BS)'), findsOneWidget);

    await tapText(tester, 'Borrow request');
    await tapText(tester, 'Cancel request');
    await tapText(tester, 'Keep it');
    expect(requests.sent, isNot(contains('cancel')));

    requests.answer = borrow(BorrowStatus.cancelled, canCancel: false);
    requests.mine = [requests.answer!];
    await tapText(tester, 'Cancel request');
    await tester.tap(find.widgetWithText(TextButton, 'Cancel request').last);
    await tester.pumpAndSettle();
    expect(find.text('You cancelled this request.'), findsOneWidget);
    await tapText(tester, 'Back');
    expect(find.text('Cancelled'), findsOneWidget);
    expect(find.text('Lend request'), findsNothing);
  });

  testWidgets('an unfinished request can be tried again', (tester) async {
    final requests = FakeRequests()..mine = [borrow(BorrowStatus.submitted)];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'Not finished');
    requests
      ..answer = borrow(BorrowStatus.listed)
      ..error = ApiException(503, '{"code": "provider_unavailable"}');
    await tapText(tester, 'Try again');
    expect(find.text(l10n.errorUnavailable), findsOneWidget);
    requests.error = null;
    await tapText(tester, 'Try again');
    expect(find.text('Approved'), findsOneWidget);
    expect(find.text('Try again'), findsNothing);
  });

  testWidgets('only the parts for the user\'s roles are shown', (tester) async {
    await open(tester, roles: {'Borrower'});
    expect(find.text('Borrow'), findsOneWidget);
    expect(find.text('Lend'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await open(tester, roles: {});
    expect(find.text('My requests'), findsNothing);
  });

  testWidgets('an ended session leads out of the requests', (tester) async {
    final requests = FakeRequests()..error = ApiException(401, '{}');
    await open(tester, page: 'My requests', requests: requests);
    expect(find.text('Enter your mobile number'), findsOneWidget);
  });

  test('every status and every known reason has a text in both languages', () {
    const codes = <String, List<String>>{
      'R01': [], 'R02': ['18', '65'], 'R03': [], 'R04': ['721'],
      'R05': ['90'], 'R06': ['500,000'], 'R07': ['3', '36'], 'R08': ['10'],
      'R09': ['50'], 'R10': ['20,000'], 'R11': ['0'], 'R12': ['3'],
      'R13': ['40'], 'R14': ['5'], 'R15': ['4'], 'R16': ['True'],
      'R17': ['90'], 'R18': ['0'], 'POINTS': [], 'NO_SCORE': [],
      'AMOUNT': ['300,000'], 'ALWAYS': [], 'L1': [], 'L2': ['1,000,000'],
      'L3': ['300,000'], 'L4': [], 'L5': [], //
    };
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      for (final MapEntry(:key, :value) in codes.entries) {
        final reason = Reason(code: key, text: 'missing', limits: value);
        expect(reasonText(texts, reason), isNot('missing'), reason: key);
      }
      for (final status in BorrowStatus.values) {
        expect(statusText(texts, borrow(status)).title, isNotEmpty);
      }
      for (final status in LendStatus.values) {
        expect(statusText(texts, lend(status)).title, isNotEmpty);
      }
    }
  });

  testWidgets('screens fit a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    final requests = FakeRequests()
      ..mine = [
        borrow(
          BorrowStatus.inReview,
          reasons: const [
            Reason(code: 'AMOUNT', text: '', limits: ['300,000']),
          ],
        ),
      ];
    for (final page in [ne.borrowTitle, ne.lendTitle, ne.myRequests]) {
      await pumpApp(
        tester,
        FakeRepository(approved(hasPassword: true)),
        session: FakeSessionStore(token: 't'),
        requests: requests,
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      await tester.ensureVisible(find.text(page));
      await tapText(tester, page);
      expect(tester.takeException(), isNull, reason: page);
      if (page == ne.myRequests) {
        await tester.ensureVisible(find.text(ne.statusInReview));
        await tapText(tester, ne.statusInReview);
        expect(find.text(ne.statusInReviewTitle), findsOneWidget);
        expect(tester.takeException(), isNull);
      }
      await tester.pumpWidget(const SizedBox());
    }
  });
}
