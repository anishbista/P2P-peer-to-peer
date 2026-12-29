import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/agreements/data/agreements_repository.dart';
import 'package:p2p_mobile/features/agreements/domain/agreement.dart';
import 'package:p2p_mobile/features/market/domain/market.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/features/registration/presentation/error_text.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../market/market_test.dart' show FakeMarket, pledge;
import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show fill, isEnabled, openFromHome, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, borrow;

final l10n = AppLocalizationsEn();
final day = DateTime(2026, 12, 24);

Agreement agreement({
  int me = 3,
  Set<int> signed = const {},
  BorrowStatus stage = BorrowStatus.signing,
  ({String code, String text})? problem,
}) => Agreement(
  id: 'a1',
  stage: stage,
  firstName: 'Sita',
  amount: '200000.00',
  signUntil: DateTime(2026, 12, 27),
  isReady: problem?.code != 'agreement_not_ready',
  fingerprint: 'f' * 64,
  myNumber: me,
  signedOn: signed.contains(me) ? day : null,
  canSign: problem == null && !signed.contains(me),
  problem: problem,
  signers: [
    for (var number = 0; number <= 8; number++)
      (
        number: number,
        isMe: number == me,
        amount: number == 0 ? null : '25000.00',
        signedOn: signed.contains(number) ? day : null,
      ),
  ],
);

class FakeAgreements implements AgreementsRepository {
  FakeAgreements(this.now);
  Agreement now;
  Agreement? afterSigning;
  Object? error;
  final sent = <String>[];

  T _do<T>(String name, T Function() value) {
    sent.add(name);
    if (error != null) throw error!;
    return value();
  }

  @override
  Future<Agreement> agreement(String id) async => now;

  @override
  Future<Uint8List> file(String id) async =>
      _do('file $id', () => Uint8List.fromList([1, 2, 3]));

  @override
  Future<void> sendCode(String id) async => _do('code $id', () {});

  @override
  Future<Agreement> sign(Agreement agreement, String code) async => _do(
    'sign $code ${agreement.fingerprint.substring(0, 3)}',
    () => afterSigning!,
  );
}

void main() {
  final signing = pledge(
    stage: BorrowStatus.signing,
    canCancel: false,
    agreement: 'a1',
  );

  Future<FakeAgreements> open(
    WidgetTester tester,
    Agreement now, {
    Pledge? from,
  }) async {
    final fake = FakeAgreements(now);
    final mine = from ?? signing;
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      market: FakeMarket()
        ..mine = [mine]
        ..answer = mine,
      agreements: fake,
    );
    await openFromHome(tester, 'My pledges');
    await tapText(tester, 'NPR 25,000.00');
    return fake;
  }

  Future<void> readIt(WidgetTester tester) async {
    await tapText(tester, 'Read the agreement');
    expect(find.text('PDF of 3 bytes'), findsOneWidget);
    await tapText(tester, 'Back');
  }

  testWidgets('read, agree, ask for a code, sign', (tester) async {
    final fake = await open(tester, agreement());
    await tapText(tester, 'Read and sign');
    expect(find.text('Lender 3'), findsOneWidget);
    expect(find.text('NPR 25,000.00'), findsOneWidget);
    expect(find.text('27 Dec 2026 (12 Poush 2083 BS)'), findsOneWidget);
    expect(find.text(l10n.pledgeRisk), findsOneWidget);

    // The box cannot be ticked before the file was on the screen.
    await tapText(tester, l10n.haveRead);
    expect(isEnabled(tester, 'Send me a code'), isFalse);
    await readIt(tester);
    expect(find.text(l10n.openItFirst), findsNothing);
    expect(isEnabled(tester, 'Send me a code'), isFalse);
    await tapText(tester, l10n.haveRead);
    expect(find.text('6-digit code'), findsNothing);
    await tapText(tester, 'Send me a code');
    expect(find.text(l10n.codeSentHelp), findsOneWidget);

    await fill(tester, '6-digit code', '111111');
    fake.error = ApiException(400, '{"code": "otp_invalid"}');
    await tapText(tester, 'Sign');
    expect(find.text('The code is not correct.'), findsOneWidget);

    fake
      ..error = null
      ..afterSigning = agreement(signed: {0, 3});
    await fill(tester, '6-digit code', '123456');
    await tapText(tester, 'Sign');
    expect(fake.sent, [
      'file a1',
      'code a1',
      'sign 111111 fff',
      'sign 123456 fff',
    ]);
    expect(find.text(l10n.agreementSignedHelp), findsOneWidget);
    expect(find.text('Lender 3 (you)'), findsOneWidget);
    expect(find.text('Signed'), findsNWidgets(2));
    expect(find.text('Not yet'), findsNWidgets(7));
    expect(find.text('Sign'), findsNothing);
  });

  testWidgets('a new code can be asked for', (tester) async {
    final fake = await open(tester, agreement());
    await tapText(tester, 'Read and sign');
    await readIt(tester);
    await tapText(tester, l10n.haveRead);
    await tapText(tester, 'Send me a code');
    expect(find.text('Send another code'), findsNothing);
    await tester.pump(const Duration(seconds: 60));
    await tapText(tester, 'Send another code');
    expect(fake.sent, ['file a1', 'code a1', 'code a1']);
  });

  testWidgets('too soon for a code: the button counts down', (tester) async {
    final fake = await open(tester, agreement());
    await tapText(tester, 'Read and sign');
    await readIt(tester);
    await tapText(tester, l10n.haveRead);
    fake.error = ApiException(429, '{"code": "otp_too_soon"}');
    await tapText(tester, 'Send me a code');
    expect(find.text(l10n.errorOtpTooSoon), findsOneWidget);
    expect(find.text('Send me a code'), findsNothing);
    expect(find.textContaining('Send a new code in'), findsOneWidget);
    await tester.pump(const Duration(seconds: 60));
    fake.error = null;
    await tapText(tester, 'Send me a code');
    expect(find.text(l10n.codeSentHelp), findsOneWidget);
  });

  testWidgets('a file that cannot be loaded does not count as read', (
    tester,
  ) async {
    final fake = await open(tester, agreement());
    await tapText(tester, 'Read and sign');
    fake.error = ApiException(409, '{"code": "agreement_not_ready"}');
    await tapText(tester, 'Read the agreement');
    expect(find.text(l10n.errorAgreementNotReady), findsOneWidget);
    await tapText(tester, 'Back');
    expect(find.text(l10n.openItFirst), findsOneWidget);
  });

  testWidgets('not ready yet: try again', (tester) async {
    final fake = await open(
      tester,
      agreement(problem: (code: 'agreement_not_ready', text: 'x')),
    );
    await tapText(tester, 'Read and sign');
    expect(find.text(l10n.errorAgreementNotReady), findsOneWidget);
    expect(find.text('Read the agreement'), findsNothing);
    fake.now = agreement();
    await tapText(tester, 'Try again');
    expect(find.text('Send me a code'), findsOneWidget);
  });

  testWidgets('everyone has signed', (tester) async {
    await open(
      tester,
      agreement(
        stage: BorrowStatus.funding,
        signed: {0, 1, 2, 3, 4, 5, 6, 7, 8},
      ),
      from: pledge(
        stage: BorrowStatus.funding,
        canCancel: false,
        agreement: 'a1',
      ),
    );
    expect(find.text(l10n.pledgeSignedHelp), findsOneWidget);
    await tapText(tester, 'See the agreement');
    expect(find.text(l10n.agreementDoneHelp), findsOneWidget);
    expect(find.text('Signed'), findsNWidgets(9));
    expect(find.text('Read the agreement'), findsOneWidget);
  });

  testWidgets('the borrower signs from their request', (tester) async {
    final requests = FakeRequests()
      ..mine = [borrow(BorrowStatus.signing, agreement: 'a1')]
      ..answer = borrow(BorrowStatus.funding, agreement: 'a1');
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: {'Borrower'})),
      session: FakeSessionStore(token: 't'),
      requests: requests,
      agreements: FakeAgreements(agreement(me: 0)),
    );
    await openFromHome(tester, 'My requests');
    await tapText(tester, 'Borrow request');
    await tapText(tester, 'Read and sign');
    expect(find.text('The borrower'), findsOneWidget);
    expect(find.text('Your share'), findsNothing);
    expect(find.text(l10n.pledgeRisk), findsNothing); // It is not their risk.
    await tapText(tester, 'Back');
    // The page reads the request again.
    expect(find.text(l10n.statusFundingHelp), findsOneWidget);
  });

  testWidgets('a reminder shows the last day in both calendars', (
    tester,
  ) async {
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true)),
      session: FakeSessionStore(token: 't'),
      requests: FakeRequests(),
      messages: FakeMessages([
        Message(
          id: 1,
          code: 'pledge_sign',
          text: 'Plain English',
          sentOn: day,
          isRead: false,
          data: const {'amount': '25,000', 'until': '2026-12-27'},
          about: 'pledge',
          aboutId: 'p1',
        ),
      ]),
    );
    await openFromHome(tester, 'Messages');
    expect(
      find.textContaining('The last day is 27 Dec 2026 (12 Poush 2083 BS).'),
      findsOneWidget,
    );
  });

  test('every code of the server has a text in both languages', () {
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      for (final code in [
        'agreement_not_ready',
        'agreement_changed',
        'agreement_not_read',
        'signing_closed',
        'rate_not_allowed',
        'already_signed',
      ]) {
        expect(codeText(texts, code), isNotNull, reason: code);
      }
    }
  });

  test('reads what the server sends', () {
    final read = Agreement.fromJson({
      'id': 'a1',
      'stage': 'SIGNING',
      'first_name': 'Sita',
      'amount': '200000.00',
      'sign_until': '2026-12-27',
      'is_ready': false,
      'fingerprint': '',
      'my_number': 1,
      'signed_on': null,
      'can_sign': false,
      'problem': {'code': 'agreement_not_ready', 'text': 'Later'},
      'signers': [
        {
          'number': 0,
          'is_me': false,
          'amount': null,
          'signed_on': '2026-12-24',
        },
        {'number': 1, 'is_me': true, 'amount': '25000.00', 'signed_on': null},
      ],
    });
    expect(read.problem, (code: 'agreement_not_ready', text: 'Later'));
    expect(read.me.amount, '25000.00');
    expect(read.signers.first.signedOn, day);
  });

  testWidgets('the page fits a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    for (final now in [
      agreement(),
      agreement(signed: {3}),
    ]) {
      await pumpApp(
        tester,
        FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
        session: FakeSessionStore(token: 't'),
        requests: FakeRequests(),
        market: FakeMarket()..mine = [signing],
        agreements: FakeAgreements(now),
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      for (final text in [ne.myPledges, 'NPR 25,000.00', ne.readAndSign]) {
        await tester.ensureVisible(find.text(text));
        await tester.pumpAndSettle();
        await tapText(tester, text);
      }
      expect(find.text(ne.readAgreement), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });
}
