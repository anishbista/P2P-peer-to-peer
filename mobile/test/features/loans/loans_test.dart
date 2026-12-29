import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/loans/data/loans_repository.dart';
import 'package:p2p_mobile/features/loans/domain/loans.dart';
import 'package:p2p_mobile/features/loans/presentation/labels.dart';
import 'package:p2p_mobile/features/market/domain/market.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/features/messages/presentation/messages_screen.dart';
import 'package:p2p_mobile/features/registration/presentation/error_text.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../market/market_test.dart' show FakeMarket, pledge;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show openFromHome, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, borrow;

final l10n = AppLocalizationsEn();
final due = DateTime(2027, 1, 24);

NextPayment next({int number = 1, bool canPay = true, bool isLate = false}) =>
    NextPayment(
      number: number,
      dueDate: due,
      amount: '17583.18',
      opensOn: DateTime(2027, 1, 25),
      canPay: canPay,
      isLate: isLate,
    );

MyLoan aLoan({
  LoanStatus status = LoanStatus.active,
  NextPayment? next,
  String? underWay,
  bool failedBefore = false,
  bool canPayOff = true,
  DateTime? paysOffFrom,
  List<LoanInstalment>? instalments,
  List<Repayment> payments = const [],
}) => MyLoan(
  id: 'b1',
  status: status,
  amount: '200000.00',
  ratePct: '10.00',
  termMonths: 12,
  purpose: 'Home repair',
  paidOutOn: DateTime(2026, 12, 24),
  closedOn: status == LoanStatus.closed ? due : null,
  paid: '17583.18',
  left: '193414.97',
  next: next,
  underWay: underWay,
  failedBefore: failedBefore,
  canPayOff: canPayOff,
  paysOffFrom: paysOffFrom,
  instalments:
      instalments ??
      [
        for (final (index, state) in InstalmentState.values.indexed)
          LoanInstalment(
            number: index + 1,
            dueDate: due,
            amount: '17583.18',
            state: state,
          ),
      ],
  payments: payments,
);

const totals = LentTotals(
  lent: '25000.00',
  received: '2197.90',
  interest: '208.33',
  toCome: '24176.87',
  late: '0.00',
  lost: '0.00',
);

LentLoan lentLoan({
  LoanStatus status = LoanStatus.active,
  LentTotals totals = totals,
  List<ReceivedPart>? received,
}) => LentLoan(
  pledgeId: 'p1',
  status: status,
  firstName: 'Sita',
  purpose: 'Home repair',
  ratePct: '10.00',
  paidOutOn: DateTime(2026, 12, 24),
  totals: totals,
  nextDate: status == LoanStatus.active ? due : null,
  nextAmount: status == LoanStatus.active ? '2197.89' : null,
  received:
      received ??
      [
        ReceivedPart(
          paidOn: due,
          amount: '2197.90',
          interest: '208.33',
          hasArrived: true,
        ),
      ],
);

class FakeLoans implements LoansRepository {
  MyLoan mine = aLoan(next: next());
  LentLoan lentOne = lentLoan();
  bool isEmpty = false;
  Object? error;

  /// Only for the list, as on the home screen.
  Object? listError;

  /// The loan after the next thing that is sent.
  MyLoan? after;
  final sent = <String>[];

  Future<void> _do(String name) async {
    sent.add(name);
    if (error != null) throw error!;
    mine = after ?? mine;
  }

  @override
  Future<List<MyLoan>> loans() async {
    if (listError != null) throw listError!;
    return isEmpty ? [] : [mine];
  }

  @override
  Future<MyLoan> loan(String id) async => mine;

  @override
  Future<void> pay(String id, int number) => _do('pay $id $number');

  @override
  Future<Payoff> payoff(String id) async {
    if (error != null) throw error!;
    return const Payoff(
      amount: '200053.76',
      principal: '200000.00',
      interest: '53.76',
    );
  }

  @override
  Future<void> payOff(String id, String amount) => _do('payoff $id $amount');

  @override
  Future<Portfolio> portfolio() async =>
      Portfolio(totals: lentOne.totals, loans: isEmpty ? const [] : [lentOne]);

  @override
  Future<LentLoan> lent(String pledgeId) async => lentOne;
}

void main() {
  Future<void> open(
    WidgetTester tester,
    FakeLoans loans, {
    String role = 'Borrower',
    List<String> path = const ['My loans', 'NPR 200,000.00'],
    FakeRequests? requests,
    FakeMarket? market,
    FakeMessages? messages,
    String language = 'en',
    Size size = const Size(800, 3200),
    double textScale = 1,
  }) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {role})),
      session: FakeSessionStore(token: 't'),
      requests: requests ?? FakeRequests(),
      market: market ?? FakeMarket(),
      messages: messages,
      loans: loans,
      language: language,
      size: size,
      textScale: textScale,
    );
    final texts = lookupAppLocalizations(Locale(language));
    for (final (index, text) in path.indexed) {
      if (index == 0) {
        await openFromHome(tester, text, texts);
        continue;
      }
      await tester.ensureVisible(find.text(text).first);
      await tester.pumpAndSettle();
      await tester.tap(find.text(text).first);
      await tester.pumpAndSettle();
    }
  }

  Future<void> answer(WidgetTester tester, String label) async {
    await tester.tap(find.widgetWithText(TextButton, label).last);
    await tester.pumpAndSettle();
  }

  testWidgets('a borrower pays the next instalment', (tester) async {
    final loans = FakeLoans();
    await open(tester, loans);
    expect(find.text('Running'), findsOneWidget);
    expect(find.text('24 Jan 2027 (10 Magh 2083 BS)'), findsWidgets);
    expect(
      find.text('NPR 17,583.18 paid, NPR 193,414.97 still to pay'),
      findsOneWidget,
    );
    for (final label in ['Paid', 'On its way', 'Late', 'To pay']) {
      expect(find.text(label), findsOneWidget);
    }

    await tapText(tester, 'Pay NPR 17,583.18 now');
    expect(find.textContaining(l10n.payInstalmentBody), findsOneWidget);
    await answer(tester, 'Go back');
    expect(loans.sent, isEmpty);

    loans.after = aLoan(underWay: '17583.18', canPayOff: false);
    await tapText(tester, 'Pay NPR 17,583.18 now');
    await answer(tester, 'Pay');
    expect(loans.sent, ['pay b1 1']);
    expect(find.text(l10n.payAsked('NPR 17,583.18')), findsOneWidget);
    expect(find.text('Pay NPR 17,583.18 now'), findsNothing);

    loans.mine = aLoan(
      next: next(number: 2, canPay: false),
      canPayOff: false,
      paysOffFrom: due,
      payments: [
        Repayment(
          number: 1,
          paidOn: due,
          amount: '17583.18',
          interest: '1666.67',
        ),
      ],
    );
    await tapText(tester, 'Look again');
    expect(find.text('What you have paid'), findsOneWidget);
    expect(find.textContaining('NPR 1,666.67 is interest'), findsOneWidget);
    expect(
      find.text('You can pay this from 25 Jan 2027 (11 Magh 2083 BS) on.'),
      findsOneWidget,
    );
    // Paid before its day, so paying everything off has to wait.
    expect(find.text(l10n.payOffAsk), findsNothing);
    expect(
      find.text(l10n.payOffFrom('24 Jan 2027 (10 Magh 2083 BS)')),
      findsOneWidget,
    );
  });

  testWidgets('a payment that did not work, and one that is late', (
    tester,
  ) async {
    final loans = FakeLoans()
      ..mine = aLoan(
        status: LoanStatus.late,
        next: next(isLate: true),
        failedBefore: true,
      );
    await open(tester, loans);
    expect(find.text('Payment is late'), findsOneWidget);
    expect(find.text(l10n.paymentFailedBefore), findsOneWidget);
    loans.error = ApiException(409, '{"code": "payment_not_due"}');
    await tapText(tester, 'Pay NPR 17,583.18 now');
    await answer(tester, 'Pay');
    expect(find.text(l10n.errorPaymentNotDue), findsOneWidget);
  });

  testWidgets('paying everything back shows the cost of today first', (
    tester,
  ) async {
    final loans = FakeLoans()..after = aLoan(status: LoanStatus.closed);
    await open(tester, loans);
    await tapText(tester, l10n.payOffAsk);
    expect(find.text('Pay NPR 200,053.76?'), findsOneWidget);
    expect(
      find.textContaining(l10n.payOffBody('NPR 200,000.00', 'NPR 53.76')),
      findsOneWidget,
    );
    await answer(tester, 'Go back');
    expect(loans.sent, isEmpty);
    await tapText(tester, l10n.payOffAsk);
    await answer(tester, 'Pay');
    expect(loans.sent, ['payoff b1 200053.76']);
    expect(find.text(l10n.loanClosedHelp), findsOneWidget);
    expect(find.text('Next payment'), findsNothing);
  });

  testWidgets('the books are not ready for paying everything back', (
    tester,
  ) async {
    final loans = FakeLoans();
    await open(tester, loans);
    loans.error = ApiException(409, '{"code": "books_not_ready"}');
    await tapText(tester, l10n.payOffAsk);
    expect(find.text(l10n.errorBooksNotReady), findsOneWidget);
  });

  testWidgets('just after the payout there is no table yet', (tester) async {
    await open(tester, FakeLoans()..mine = aLoan(instalments: const []));
    expect(find.text(l10n.loanTableNotReady), findsOneWidget);
    expect(find.text('All instalments'), findsNothing);
  });

  testWidgets('no loans yet', (tester) async {
    await open(tester, FakeLoans()..isEmpty = true, path: ['My loans']);
    expect(find.text(l10n.noMyLoans), findsOneWidget);
  });

  testWidgets('a paid out request leads to its loan', (tester) async {
    await open(
      tester,
      FakeLoans(),
      requests: FakeRequests()
        ..mine = [borrow(BorrowStatus.paidOut, canCancel: false)],
      path: ['My requests', 'Borrow request', 'See my loan'],
    );
    expect(find.text('Pay NPR 17,583.18 now'), findsOneWidget);
  });

  testWidgets('a lender sees what came back', (tester) async {
    await open(
      tester,
      FakeLoans(),
      role: 'Lender',
      path: ['My earnings', 'Sita · Home repair'],
    );
    for (final text in [
      'NPR 25,000.00', // lent
      'NPR 208.33', // interest
      'NPR 24,176.87', // still to come
      'NPR 2,197.89', // the next part
      l10n.toComeRisk,
      'Of this, NPR 208.33 is interest',
    ]) {
      expect(find.text(text), findsOneWidget, reason: text);
    }
    expect(find.text('NPR 2,197.90'), findsNWidgets(2));
    expect(find.text('NPR 0.00'), findsNWidgets(2)); // late and lost
  });

  testWidgets('a late loan, and money on its way', (tester) async {
    final late = lentLoan(
      status: LoanStatus.late,
      totals: const LentTotals(
        lent: '25000.00',
        received: '0.00',
        interest: '0.00',
        toCome: '26374.77',
        late: '2197.90',
        lost: '0.00',
      ),
      received: [
        ReceivedPart(
          paidOn: due,
          amount: '2197.90',
          interest: '208.33',
          hasArrived: false,
        ),
      ],
    );
    await open(
      tester,
      FakeLoans()..lentOne = late,
      role: 'Lender',
      market: FakeMarket()
        ..mine = [
          pledge(
            status: PledgeStatus.lent,
            stage: BorrowStatus.paidOut,
            canCancel: false,
          ),
        ],
      path: ['My pledges', 'NPR 25,000.00', 'See what came back'],
    );
    expect(find.text(l10n.lentLateHelp), findsOneWidget);
    expect(find.text('On its way'), findsOneWidget);
  });

  testWidgets('a borrower can still pay after a write-off', (tester) async {
    final loans = FakeLoans()
      ..mine = aLoan(
        status: LoanStatus.writtenOff,
        next: next(number: 4, isLate: true),
        canPayOff: false,
      );
    await open(tester, loans, path: ['My loans', 'NPR 200,000.00']);
    expect(find.text(l10n.loanWrittenOff), findsOneWidget);
    expect(find.text(l10n.loanWrittenOffHelp), findsOneWidget);
    expect(find.text(l10n.payOffTitle), findsNothing); // only instalments
    await tapText(tester, 'Pay NPR 17,583.18 now');
    await tapText(tester, l10n.payYes);
    expect(loans.sent, ['pay b1 4']);
  });

  testWidgets('a lender sees what is lost', (tester) async {
    final lost = lentLoan(
      status: LoanStatus.writtenOff,
      totals: const LentTotals(
        lent: '25000.00',
        received: '6593.70',
        interest: '575.12',
        toCome: '0.00',
        late: '0.00',
        lost: '18981.42',
      ),
    );
    await open(
      tester,
      FakeLoans()..lentOne = lost,
      role: 'Lender',
      path: ['My earnings', 'Sita · Home repair'],
    );
    expect(find.text(l10n.lentWrittenOffHelp), findsOneWidget);
    expect(find.text('NPR 18,981.42'), findsOneWidget);
    expect(find.text(l10n.toComeRisk), findsNothing); // nothing is to come
  });

  testWidgets('nothing lent yet', (tester) async {
    await open(
      tester,
      FakeLoans()..isEmpty = true,
      role: 'Lender',
      path: ['My earnings'],
    );
    expect(find.text(l10n.noLentLoans), findsOneWidget);
    expect(find.text('Still to come'), findsNothing);
  });

  Message message(String code, String about) => Message(
    id: 1,
    code: code,
    text: 'plain',
    sentOn: due,
    isRead: false,
    about: about,
    aboutId: 'x',
    data: const {
      'amount': '2,197.90',
      'until': '2027-01-24',
      'principal': '1,989.57',
      'interest': '208.33',
      'days': '90',
      'left': '18,981.43',
      'lost': '18,981.43',
    },
  );

  testWidgets('messages open the loan', (tester) async {
    for (final (code, about, role, text, opens) in [
      (
        'loan_due_soon',
        'loan',
        'Borrower',
        l10n.messageLoanDueSoon(
          'NPR 2,197.90',
          '24 Jan 2027 (10 Magh 2083 BS)',
        ),
        'Pay NPR 17,583.18 now',
      ),
      (
        'lent_paid',
        'lent',
        'Lender',
        l10n.messageLentPaid('NPR 2,197.90', 'NPR 1,989.57', 'NPR 208.33'),
        'What came back',
      ),
    ]) {
      await open(
        tester,
        FakeLoans(),
        role: role,
        messages: FakeMessages([message(code, about)]),
        path: ['Messages', text],
      );
      expect(find.text(opens), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    }
  });

  test('reads what the server sends', () {
    final mine = MyLoan.fromJson({
      'id': 'b1',
      'status': 'ACTIVE',
      'amount': '200000.00',
      'rate_pct': '10.00',
      'term_months': 12,
      'purpose': 'Home repair',
      'paid_out_on': '2026-12-24',
      'closed_on': null,
      'paid': '17583.18',
      'left': '193414.97',
      'next': {
        'number': 2,
        'due_date': '2027-02-24',
        'amount': '17583.18',
        'opens_on': '2027-01-25',
        'can_pay': false,
        'is_late': false,
      },
      'under_way': null,
      'failed_before': false,
      'can_pay_off': false,
      'pays_off_from': '2027-01-24',
      'instalments': [
        {
          'number': 1,
          'due_date': '2027-01-24',
          'amount': '17583.18',
          'principal': '15916.51',
          'interest': '1666.67',
          'state': 'PAID',
          'paid_on': '2027-01-10',
        },
      ],
      'payments': [
        {
          'number': null,
          'paid_on': '2027-01-10',
          'amount': '17583.18',
          'principal': '15916.51',
          'interest': '1666.67',
        },
      ],
    });
    expect(mine.next!.number, 2);
    expect(mine.paysOffFrom, due);
    expect(mine.instalments.single.state, InstalmentState.paid);
    expect(mine.payments.single.number, isNull);

    final portfolio = Portfolio.fromJson({
      'totals': {
        'lent': '25000.00',
        'received': '2197.90',
        'interest': '208.33',
        'to_come': '24176.87',
        'late': '0.00',
        'lost': '0.00',
      },
      'loans': <Object>[],
    });
    expect(portfolio.totals.toCome, '24176.87');
  });

  test('every status, code and message has a text in both languages', () {
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      for (final code in [
        'amount_changed',
        'payoff_not_yet',
        'books_not_ready',
      ]) {
        expect(codeText(texts, code), isNotNull, reason: code);
      }
      for (final code in [
        'loan_due_soon',
        'loan_due_today',
        'loan_payment_arrived',
        'loan_payment_failed',
        'loan_closed',
        'loan_late',
        'loan_written_off',
        'lent_paid',
        'lent_closed',
        'lent_late',
        'lent_caught_up',
        'lent_defaulted',
        'lent_written_off',
        'lent_recovered',
      ]) {
        final text = messageText(texts, message(code, 'loan'), 'today');
        expect(text, isNot('plain'), reason: code);
        expect(text, contains('NPR 2,197.90'), reason: code);
      }
      for (final code in ['loan_caught_up', 'loan_defaulted']) {
        final text = messageText(texts, message(code, 'loan'));
        expect(text, isNot('plain'), reason: code);
        expect(text, isNot(contains('null')), reason: code);
      }
      for (final status in LoanStatus.values) {
        expect(loanText(texts, aLoan(status: status)).help, isNotEmpty);
        expect(lentText(texts, lentLoan(status: status)).help, isNotEmpty);
      }
      for (final state in InstalmentState.values) {
        expect(instalmentText(texts, state).label, isNotEmpty);
      }
    }
  });

  testWidgets('the pages fit a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    for (final (role, path) in [
      ('Borrower', [ne.myLoans, 'NPR 200,000.00']),
      ('Lender', [ne.myEarnings, 'Sita · ${ne.purposeHome}']),
    ]) {
      await open(
        tester,
        FakeLoans(),
        role: role,
        path: path,
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      expect(find.text(ne.loanTitle), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });
}
