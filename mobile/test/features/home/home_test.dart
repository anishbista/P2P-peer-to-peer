import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/core/format/dates.dart';
import 'package:p2p_mobile/core/format/money.dart';
import 'package:p2p_mobile/core/platform/platform_settings.dart';
import 'package:p2p_mobile/features/home/domain/home.dart';
import 'package:p2p_mobile/features/loans/domain/loans.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';

import '../loans/loans_test.dart' show FakeLoans, aLoan, lentLoan, next;
import '../market/market_test.dart' show FakeMarket;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show openFromHome, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, borrow, lend;

final l10n = AppLocalizationsEn();
final today = DateTime(2027, 1, 13); // the next payment is due on 24 January

MyLoan loanDue(DateTime day, {String? underWay, String left = '100.10'}) =>
    MyLoan(
      id: '$day',
      status: LoanStatus.active,
      amount: '200.00',
      ratePct: '10.00',
      termMonths: 2,
      purpose: 'Education',
      paidOutOn: day,
      paid: '100.05',
      left: left,
      underWay: underWay,
      next: NextPayment(
        number: 1,
        dueDate: day,
        amount: '100.05',
        opensOn: day,
        canPay: true,
      ),
      instalments: [
        LoanInstalment(
          number: 1,
          dueDate: day,
          amount: '100.05',
          state: InstalmentState.open,
        ),
      ],
    );

void main() {
  Future<FakeLoans> home(
    WidgetTester tester, {
    FakeLoans? loans,
    FakeRequests? requests,
    Set<String> roles = const {'Borrower'},
    String language = 'en',
    Size size = const Size(400, 2600),
    double textScale = 1,
    DateTime? day,
  }) async {
    final all = loans ?? FakeLoans();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: roles)),
      session: FakeSessionStore(token: 't'),
      loans: all,
      requests: requests,
      market: FakeMarket(),
      language: language,
      size: size,
      textScale: textScale,
      today: day ?? today,
    );
    return all;
  }

  group('sums', () {
    test('several loans: exact sums, and the earliest payment is next', () {
      final sums = BorrowSummary.of([
        loanDue(DateTime(2027, 3, 1)),
        loanDue(DateTime(2027, 2, 1)),
        aLoan(status: LoanStatus.closed),
      ]);
      expect(sums.running, hasLength(2));
      expect(fromPaisa(sums.left), '200.20');
      expect(fromPaisa(sums.paid), '200.10');
      expect(sums.percent, 49);
      expect(sums.next!.payment.dueDate, DateTime(2027, 2, 1));
      expect(sums.lastPayment, DateTime(2027, 3, 1));
    });

    test('a payment on its way is not asked for again', () {
      final sums = BorrowSummary.of([
        loanDue(DateTime(2027, 2, 1), underWay: '100.05'),
        loanDue(DateTime(2027, 3, 1)),
      ]);
      expect(sums.next!.payment.dueDate, DateTime(2027, 3, 1));
      expect(sums.onItsWay!.underWay, '100.05');
    });

    test('just after the payout there is no table', () {
      final sums = BorrowSummary.of([aLoan(instalments: const [])]);
      expect(sums.isWaitingForTable, isTrue);
      expect(sums.lastPayment, isNull);
    });

    test('a lender: all parts of the earliest day together', () {
      final one = lentLoan();
      final sums = LendSummary.of(
        Portfolio(totals: one.totals, loans: [one, one]),
      );
      expect(sums.nextAmount, '4395.78');
      expect(sums.percent, 8);
      final none = LendSummary.of(
        Portfolio(
          totals: one.totals,
          loans: [lentLoan(status: LoanStatus.closed)],
        ),
      );
      expect((none.nextDate, none.nextAmount), (null, null));
    });

    test('the request that needs the user comes first', () {
      final waiting = borrow(BorrowStatus.inReview);
      final signing = borrow(BorrowStatus.signing);
      final done = borrow(BorrowStatus.paidOut);
      expect(openRequest([waiting, signing], lending: false), signing);
      expect(openRequest([done, waiting], lending: false), waiting);
      expect(openRequest([done], lending: false), isNull);
      expect(openRequest([waiting], lending: true), isNull);
      final asked = lend(LendStatus.inReview);
      expect(openRequest([waiting, asked], lending: true), asked);
    });

    test('paisa to text and back, and days between dates', () {
      for (final amount in ['0.00', '0.05', '1.00', '17583.18']) {
        expect(fromPaisa(toPaisa(amount)!), amount);
      }
      expect(daysBetween(today, DateTime(2027, 1, 24)), 11);
      expect(daysBetween(today, DateTime(2027, 1, 12)), -1);
    });

    test('an older server does not send the date', () {
      final json = {'active_scenario': 'LEGAL_CAP'};
      expect(PlatformSettings.fromJson(json).today, isNull);
      expect(
        PlatformSettings.fromJson({...json, 'today': '2027-01-13'}).today,
        today,
      );
    });
  });

  testWidgets('a borrower sees what is left and when to pay', (tester) async {
    await home(tester);
    expect(find.text('Wed, 13 Jan · 29 Poush'), findsOneWidget);
    expect(find.text('Good morning, Sita'), findsOneWidget);
    expect(find.text('NPR 193,414.97'), findsOneWidget);
    expect(find.text('8% paid back'), findsOneWidget);
    expect(
      find.text('Due in 11 days\n24 Jan 2027 (10 Magh 2083 BS)'),
      findsOneWidget,
    );
    expect(find.text('Jan 2027'), findsOneWidget);
    expect(find.text('Magh 2083 BS'), findsOneWidget);
    expect(find.text('2 of 5 instalments paid'), findsOneWidget);
    await tapText(tester, 'Pay now');
    expect(find.text('Pay NPR 17,583.18 now'), findsOneWidget);
  });

  testWidgets('nothing to pay yet: no "Pay now"', (tester) async {
    await home(
      tester,
      loans: FakeLoans()..mine = aLoan(next: next(canPay: false)),
    );
    expect(find.text('Pay now'), findsNothing);
    expect(find.text('See my loan'), findsOneWidget);
  });

  testWidgets('late is said politely, never in red', (tester) async {
    await home(
      tester,
      loans: FakeLoans()
        ..mine = aLoan(status: LoanStatus.late, next: next(isLate: true)),
      day: DateTime(2027, 2, 1),
    );
    expect(find.textContaining('Payment is late'), findsWidgets);
    expect(find.textContaining('Due in'), findsNothing);
  });

  testWidgets('a payment on its way is not asked for again', (tester) async {
    await home(
      tester,
      loans: FakeLoans()..mine = aLoan(next: next(), underWay: '17583.18'),
    );
    expect(find.text('On its way'), findsOneWidget);
    expect(find.text('Pay now'), findsNothing);
  });

  testWidgets('just after the payout', (tester) async {
    await home(tester, loans: FakeLoans()..mine = aLoan(instalments: const []));
    expect(find.text(l10n.loanTableNotReady), findsOneWidget);
    expect(find.text('Last payment'), findsNothing);
  });

  testWidgets('without the date of the platform only the day is shown', (
    tester,
  ) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      loans: FakeLoans(),
    );
    expect(find.text('24 Jan 2027 (10 Magh 2083 BS)'), findsOneWidget);
    expect(find.textContaining('Due in'), findsNothing);
  });

  testWidgets('the eye hides every amount and the phone remembers it', (
    tester,
  ) async {
    await home(
      tester,
      requests: FakeRequests()
        ..mine = [borrow(BorrowStatus.listed, pledged: '50000.00')],
    );
    expect(find.textContaining(RegExp(r'NPR \d')), findsWidgets);
    await tester.tap(find.byTooltip('Hide amounts'));
    await tester.pumpAndSettle();
    expect(find.textContaining(RegExp(r'NPR \d')), findsNothing);
    await tester.tap(find.byTooltip('Show amounts'));
    await tester.pumpAndSettle();
    expect(find.text('NPR 193,414.97'), findsOneWidget);
  });

  testWidgets('a new user is invited to start', (tester) async {
    await home(tester, loans: FakeLoans()..isEmpty = true);
    expect(find.text('Start your first loan'), findsOneWidget);
    expect(find.text('My loans'), findsNothing);
    await tapText(tester, l10n.myLimitAsk);
    expect(find.text('Amount (NPR)'), findsOneWidget);
  });

  testWidgets('all loans are paid back', (tester) async {
    await home(
      tester,
      loans: FakeLoans()..mine = aLoan(status: LoanStatus.closed),
    );
    expect(find.text('Everything is paid back'), findsOneWidget);
  });

  testWidgets('a request under way is on the home screen', (tester) async {
    final requests = FakeRequests()..mine = [borrow(BorrowStatus.inReview)];
    requests.answer = requests.mine.single;
    await home(tester, requests: requests);
    final title = l10n.statusInReviewTitle;
    expect(find.textContaining('Borrow request · NPR'), findsOneWidget);
    await tapText(tester, title);
    expect(find.text('Back'), findsOneWidget);
  });

  testWidgets('loans that cannot be read: the rest still works', (
    tester,
  ) async {
    final loans = FakeLoans()..listError = ApiException(503, '');
    await home(tester, loans: loans);
    expect(find.byIcon(Icons.error_outline), findsOneWidget);
    expect(find.text(l10n.myLimitCheck), findsOneWidget);
    loans.listError = null;
    await tapText(tester, l10n.retryButton);
    expect(find.text('NPR 193,414.97'), findsOneWidget);
  });

  testWidgets('pulling down reads the numbers again', (tester) async {
    final loans = await home(tester, size: const Size(400, 800));
    loans.mine = loanDue(DateTime(2027, 2, 1), left: '777.00');
    await tester.fling(
      find.text('Good morning, Sita'),
      const Offset(0, 400),
      1000,
    );
    await tester.pumpAndSettle();
    expect(find.text('NPR 777.00'), findsOneWidget);
  });

  testWidgets('a lender sees what was lent, and the risk', (tester) async {
    await home(tester, roles: {'Lender'});
    expect(find.text('You have lent'), findsOneWidget);
    expect(find.text('NPR 25,000.00'), findsOneWidget);
    expect(find.textContaining('Expected in 11 days'), findsOneWidget);
    expect(find.text(l10n.toComeRisk), findsOneWidget);
    expect(find.text(l10n.myLimitTitle), findsNothing);
    await tapText(tester, 'Sita · Home repair');
    expect(find.text('What came back'), findsOneWidget);
  });

  testWidgets('a new lender is told that money can be lost', (tester) async {
    await home(tester, roles: {'Lender'}, loans: FakeLoans()..isEmpty = true);
    expect(find.textContaining('You can lose what you lend'), findsOneWidget);
    await tapText(tester, 'Find loans');
    expect(find.text('Filter'), findsOneWidget);
  });

  testWidgets('someone who does both can switch', (tester) async {
    await home(tester, roles: {'Borrower', 'Lender'});
    expect(find.text('Left to pay'), findsOneWidget);
    expect(find.byTooltip('Loans'), findsOneWidget);
    await tapText(tester, 'Lending');
    expect(find.text('You have lent'), findsOneWidget);
    expect(find.text('Left to pay'), findsNothing);
    await openFromHome(tester, 'My earnings');
    expect(find.text('What you lent, and what came back'), findsOneWidget);
  });

  testWidgets('back from a page, every tab is read again', (tester) async {
    final requests = FakeRequests()..mine = [borrow(BorrowStatus.signing)];
    await home(tester, requests: requests);
    await openFromHome(tester, 'My requests');
    await tapText(tester, 'Borrow request');
    requests.mine = [borrow(BorrowStatus.paidOut)];
    await tapText(tester, 'Back');
    expect(find.text('Paid out'), findsOneWidget);
  });

  testWidgets('a tab has no Back; the phone\'s back leads home', (
    tester,
  ) async {
    await home(tester);
    await openFromHome(tester, 'My loans');
    expect(find.text('Back'), findsNothing);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Good morning, Sita'), findsOneWidget);
  });

  for (final language in ['en', 'ne']) {
    for (final roles in [
      {'Borrower'},
      {'Lender'},
      {'Borrower', 'Lender'},
      <String>{},
    ]) {
      testWidgets('fits a small phone with large text ($language, $roles)', (
        tester,
      ) async {
        final texts = lookupAppLocalizations(Locale(language));
        for (final loans in [FakeLoans(), FakeLoans()..isEmpty = true]) {
          await home(
            tester,
            loans: loans,
            roles: roles,
            language: language,
            size: const Size(320, 568),
            textScale: 1.6,
          );
          expect(tester.takeException(), isNull);
          await openFromHome(tester, texts.complaintsTitle, texts);
          expect(tester.takeException(), isNull);
          await tester.pumpWidget(const SizedBox());
        }
      });
    }
  }
}
