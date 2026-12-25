import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/money/domain/payment.dart';
import 'package:p2p_mobile/features/payment_account/domain/payment_account.dart';
import 'package:p2p_mobile/features/registration/presentation/error_text.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../agreements/agreements_test.dart' show FakeAgreements, agreement;
import '../loans/loans_test.dart' show FakeLoans;
import '../market/market_test.dart' show FakeMarket;
import '../money/money_test.dart' show FakeMoney, funding;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show fill, isEnabled, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, borrow;

final l10n = AppLocalizationsEn();

void main() {
  Future<void> choose(WidgetTester tester, String bank, String number) async {
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text(bank).last);
    await tester.pumpAndSettle();
    await fill(tester, 'Account number', number);
  }

  Future<void> sayYes(WidgetTester tester, String label) async {
    await tester.tap(find.widgetWithText(TextButton, label).last);
    await tester.pumpAndSettle();
  }

  Future<FakeMoney> openPledge(
    WidgetTester tester,
    FakePaymentAccount account,
  ) async {
    final money = FakeMoney();
    final mine = funding(PaymentStatus.due);
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      market: FakeMarket()
        ..mine = [mine]
        ..answer = funding(PaymentStatus.asked),
      money: money,
      paymentAccount: account,
    );
    await tapText(tester, 'My pledges');
    await tapText(tester, 'NPR 25,000.00');
    return money;
  }

  testWidgets('the first payment asks for the account, then goes on', (
    tester,
  ) async {
    final account = FakePaymentAccount();
    final money = await openPledge(tester, account);
    await tapText(tester, 'Send NPR 25,000 now');
    expect(find.text(l10n.bankAccountFirst), findsOneWidget);
    expect(find.text('Sita Sharma'), findsOneWidget);
    expect(isEnabled(tester, 'Save and continue'), isFalse);

    await tapText(tester, l10n.bankAccountConsent);
    await choose(tester, 'NMB Bank', '1234567');
    await tapText(tester, 'Save and continue');
    expect(find.text('Enter 8 to 20 digits.'), findsOneWidget);
    expect(account.sent, isEmpty);

    await fill(tester, 'Account number', '12345678901234');
    await tapText(tester, 'Save and continue');
    expect(account.sent, ['nmb 12345678901234']);
    // Back at the payment, which says where the money comes from.
    expect(find.textContaining('From: NMB Bank, ending 1234'), findsOneWidget);
    expect(money.sent, isEmpty);
    await sayYes(tester, 'Send');
    expect(money.sent, ['share p1']);
  });

  testWidgets('going back without an account sends nothing', (tester) async {
    final money = await openPledge(tester, FakePaymentAccount());
    await tapText(tester, 'Send NPR 25,000 now');
    await tapText(tester, 'Back');
    expect(find.byType(AlertDialog), findsNothing);
    expect(isEnabled(tester, 'Send NPR 25,000 now'), isTrue);
    expect(money.sent, isEmpty);
  });

  testWidgets('the bank says no', (tester) async {
    final account = FakePaymentAccount();
    await openPledge(tester, account);
    await tapText(tester, 'Send NPR 25,000 now');
    await tapText(tester, l10n.bankAccountConsent);
    await choose(tester, 'Nabil Bank', '12345678');
    account.error = ApiException(400, '{"code": "account_not_yours"}');
    await tapText(tester, 'Save and continue');
    expect(find.text(l10n.errorAccountNotYours), findsOneWidget);
  });

  testWidgets('the account cannot be looked up', (tester) async {
    final account = FakePaymentAccount()
      ..error = ApiException(503, '{"code": "provider_unavailable"}');
    final money = await openPledge(tester, account);
    await tapText(tester, 'Send NPR 25,000 now');
    expect(find.text(l10n.errorUnavailable), findsOneWidget);
    expect(isEnabled(tester, 'Send NPR 25,000 now'), isTrue);
    expect(money.sent, isEmpty);
  });

  testWidgets('an instalment asks for it too', (tester) async {
    final loans = FakeLoans();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      loans: loans,
      paymentAccount: FakePaymentAccount(),
    );
    await tapText(tester, 'My loans');
    await tapText(tester, 'Home repair');
    await tapText(tester, 'Pay NPR 17,583.18 now');
    expect(find.text(l10n.bankAccountFirst), findsOneWidget);
    await tapText(tester, 'Back');
    expect(loans.sent, isEmpty);
    expect(isEnabled(tester, 'Pay NPR 17,583.18 now'), isTrue);
  });

  testWidgets('a borrower without a fee is asked when signing', (tester) async {
    final agreements = FakeAgreements(agreement(me: 0))
      ..error = ApiException(409, '{"code": "payment_account_needed"}');
    final account = FakePaymentAccount();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests()
        ..mine = [
          borrow(BorrowStatus.signing, canCancel: false, agreement: 'a1'),
        ],
      agreements: agreements,
      paymentAccount: account,
    );
    await tapText(tester, 'My requests');
    await tapText(tester, 'Borrow request');
    await tapText(tester, 'Read and sign');
    agreements.error = null;
    await tapText(tester, 'Read the agreement');
    await tapText(tester, 'Back');
    await tapText(tester, l10n.haveRead);
    agreements.error = ApiException(409, '{"code": "payment_account_needed"}');
    await tapText(tester, 'Send me a code');
    expect(find.text(l10n.bankAccountFirst), findsOneWidget);
    agreements.error = null;
    await tapText(tester, l10n.bankAccountConsent);
    await choose(tester, 'Nabil Bank', '12345678');
    await tapText(tester, 'Save and continue');
    expect(find.text(l10n.codeSentHelp), findsOneWidget);
  });

  testWidgets('see it and use another one', (tester) async {
    final account = FakePaymentAccount(account: nabil);
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      paymentAccount: account,
    );
    await tapText(tester, 'My bank account');
    expect(find.text('Ending 4321'), findsOneWidget);
    await tapText(tester, 'Use another account');
    await tapText(tester, 'Keep the old account');
    expect(find.text('Ending 4321'), findsOneWidget);

    await tapText(tester, 'Use another account');
    await choose(tester, 'NMB Bank', '99998888');
    await tapText(tester, l10n.bankAccountConsent);
    await tapText(tester, 'Save account');
    expect(find.text('Ending 8888'), findsOneWidget);
    expect(find.text('NMB Bank'), findsOneWidget);
  });

  test('reads what the server sends', () {
    final json = {
      'account': {
        'kind': 'BANK',
        'provider': 'Nabil Bank',
        'ending': '4321',
        'holder': 'Sita Demo',
      },
      'holder': 'Sita Demo',
      'banks': [
        {'code': 'nabil', 'name': 'Nabil Bank'},
      ],
    };
    final mine = MyPaymentAccount.fromJson(json);
    expect(mine.account!.ending, '4321');
    expect(mine.banks, {'nabil': 'Nabil Bank'});
    expect(
      MyPaymentAccount.fromJson({...json, 'account': null}).account,
      isNull,
    );
  });

  test('every error has a text in both languages', () {
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      for (final code in [
        'payment_account_needed',
        'account_not_yours',
        'account_in_use',
      ]) {
        expect(codeText(texts, code), isNotNull);
      }
    }
  });

  testWidgets('the form fits a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      paymentAccount: FakePaymentAccount(),
      language: 'ne',
      size: const Size(320, 568),
      textScale: 1.5,
    );
    await tester.ensureVisible(find.text(ne.bankAccountTitle));
    await tester.pumpAndSettle();
    await tapText(tester, ne.bankAccountTitle);
    expect(find.text(ne.accountNumber), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
