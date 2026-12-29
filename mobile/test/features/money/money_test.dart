import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/market/domain/market.dart';
import 'package:p2p_mobile/features/market/presentation/labels.dart';
import 'package:p2p_mobile/features/money/data/money_repository.dart';
import 'package:p2p_mobile/features/money/domain/payment.dart';
import 'package:p2p_mobile/features/registration/presentation/error_text.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../market/market_test.dart' show FakeMarket, pledge;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show isEnabled, openFromHome, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, borrow;

final l10n = AppLocalizationsEn();
final day = DateTime(2026, 12, 26);

Payment share(PaymentStatus status) => Payment(
  status: status,
  amount: '25000.00',
  payUntil: day,
  canPay: status == PaymentStatus.due,
);

Pledge funding(PaymentStatus? status) => pledge(
  stage: BorrowStatus.funding,
  canCancel: false,
  payment: status == null ? null : share(status),
);

class FakeMoney implements MoneyRepository {
  Object? error;
  final sent = <String>[];

  Future<void> _do(String name) async {
    sent.add(name);
    if (error != null) throw error!;
  }

  @override
  Future<void> sendShare(String pledgeId) => _do('share $pledgeId');

  @override
  Future<void> payFee(String requestId) => _do('fee $requestId');
}

void main() {
  Future<(FakeMoney, FakeMarket)> openPledge(
    WidgetTester tester,
    Pledge mine,
  ) async {
    final money = FakeMoney();
    final market = FakeMarket()
      ..mine = [mine]
      ..answer = mine;
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      market: market,
      money: money,
    );
    await openFromHome(tester, 'My pledges');
    await tapText(tester, 'NPR 25,000.00');
    return (money, market);
  }

  Future<void> sayYes(WidgetTester tester, String label) async {
    await tester.tap(find.widgetWithText(TextButton, label).last);
    await tester.pumpAndSettle();
  }

  testWidgets('a lender sends their share', (tester) async {
    final (money, market) = await openPledge(
      tester,
      funding(PaymentStatus.due),
    );
    expect(find.text('Send your share'), findsOneWidget);
    expect(
      find.text('Last day: 26 Dec 2026 (11 Poush 2083 BS)'),
      findsOneWidget,
    );
    await tapText(tester, 'Send NPR 25,000 now');
    expect(find.textContaining(l10n.sendShareBody), findsOneWidget);
    expect(
      find.textContaining('From: Nabil Bank, ending 4321'),
      findsOneWidget,
    );
    await sayYes(tester, 'Go back');
    expect(money.sent, isEmpty);

    market.answer = funding(PaymentStatus.asked);
    await tapText(tester, 'Send NPR 25,000 now');
    await sayYes(tester, 'Send');
    expect(money.sent, ['share p1']);
    expect(find.text(l10n.payAsked('NPR 25,000')), findsOneWidget);
    expect(find.text('Send NPR 25,000 now'), findsNothing);

    market.answer = funding(PaymentStatus.done);
    await tapText(tester, 'Look again');
    expect(find.text(l10n.shareArrived('NPR 25,000')), findsOneWidget);
    expect(money.sent, hasLength(1));
  });

  testWidgets('too late to send', (tester) async {
    final (money, _) = await openPledge(tester, funding(PaymentStatus.due));
    money.error = ApiException(409, '{"code": "payment_not_due"}');
    await tapText(tester, 'Send NPR 25,000 now');
    await sayYes(tester, 'Send');
    expect(find.text(l10n.errorPaymentNotDue), findsOneWidget);
  });

  testWidgets('waiting for the borrower to pay the fee', (tester) async {
    await openPledge(tester, funding(null));
    expect(find.text(l10n.pledgeSignedHelp), findsOneWidget);
    expect(find.text('Your payment'), findsNothing);
  });

  for (final (status, text) in [
    (PaymentStatus.failed, l10n.shareFailed('NPR 25,000')),
    (PaymentStatus.refunding, l10n.payRefunding('NPR 25,000')),
    (PaymentStatus.refunded, l10n.payRefunded('NPR 25,000')),
  ]) {
    testWidgets('no loan: ${status.key}', (tester) async {
      await openPledge(
        tester,
        pledge(
          status: PledgeStatus.returned,
          stage: BorrowStatus.refunded,
          canCancel: false,
          payment: share(status),
        ),
      );
      expect(find.text(text), findsOneWidget);
      expect(find.text(l10n.pledgeBackHelp), findsOneWidget);
      // "No money moved" would be wrong here.
      expect(find.text(l10n.pledgeReturnedHelp), findsNothing);
    });
  }

  testWidgets('no loan, and nothing was sent', (tester) async {
    await openPledge(
      tester,
      pledge(
        status: PledgeStatus.returned,
        stage: BorrowStatus.refunded,
        canCancel: false,
        payment: share(PaymentStatus.dropped),
      ),
    );
    expect(find.text(l10n.pledgeReturnedHelp), findsOneWidget);
    expect(find.text('Your payment'), findsNothing);
  });

  testWidgets('lent', (tester) async {
    await openPledge(
      tester,
      pledge(
        status: PledgeStatus.lent,
        stage: BorrowStatus.paidOut,
        canCancel: false,
        payment: share(PaymentStatus.done),
      ),
    );
    expect(find.text('Lent'), findsOneWidget);
    expect(find.text(l10n.pledgeLentHelp), findsOneWidget);
    // Nobody waits for other lenders any more.
    expect(find.text('Your payment'), findsNothing);
  });

  testWidgets('the borrower pays the fee, also after a cancelled try', (
    tester,
  ) async {
    BorrowRequest request(Payment fee) =>
        borrow(BorrowStatus.funding, canCancel: false, feePayment: fee);
    Payment fee(PaymentStatus status, {bool again = false}) => Payment(
      status: status,
      amount: '4000.00',
      payUntil: day,
      canPay: status == PaymentStatus.due,
      failedBefore: again,
    );
    final money = FakeMoney();
    final requests = FakeRequests()..mine = [request(fee(PaymentStatus.due))];
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      requests: requests,
      money: money,
    );
    await openFromHome(tester, 'My requests');
    await tapText(tester, 'Borrow request');
    expect(find.text(l10n.statusFeeHelp), findsOneWidget);
    requests.answer = request(fee(PaymentStatus.due, again: true));
    await tapText(tester, 'Pay the fee of NPR 4,000');
    await sayYes(tester, 'Pay');
    expect(find.text(l10n.feeCancelled), findsOneWidget);
    expect(isEnabled(tester, 'Pay the fee of NPR 4,000'), isTrue);

    requests.answer = request(fee(PaymentStatus.done));
    await tapText(tester, 'Pay the fee of NPR 4,000');
    await sayYes(tester, 'Pay');
    expect(money.sent, ['fee b1', 'fee b1']);
    expect(find.text(l10n.feePaid('NPR 4,000')), findsOneWidget);
    expect(find.text(l10n.statusFundingHelp), findsOneWidget);
  });

  test('reads what the server sends', () {
    final payment = paymentFromJson({
      'status': 'DUE',
      'amount': '25000.00',
      'pay_until': '2026-12-26',
      'can_pay': true,
      'failed_before': false,
    })!;
    expect(payment.status, PaymentStatus.due);
    expect(payment.payUntil, day);
    expect(paymentFromJson(null), isNull);
  });

  test('every stage has a text in both languages', () {
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      expect(codeText(texts, 'payment_not_due'), isNotNull);
      for (final status in [null, ...PaymentStatus.values]) {
        expect(pledgeText(texts, funding(status)).help, isNotEmpty);
      }
    }
  });

  testWidgets('the page fits a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    for (final status in [PaymentStatus.due, PaymentStatus.asked]) {
      await pumpApp(
        tester,
        FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
        session: FakeSessionStore(token: 't'),
        requests: FakeRequests(),
        market: FakeMarket()..mine = [funding(status)],
        money: FakeMoney(),
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      for (final text in [ne.myPledges, 'NPR 25,000.00']) {
        await tester.ensureVisible(find.text(text));
        await tester.pumpAndSettle();
        await tapText(tester, text);
      }
      expect(find.text(ne.payTitle), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });
}
