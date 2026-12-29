import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/features/messages/presentation/messages_screen.dart';
import 'package:p2p_mobile/features/money/domain/payment.dart';
import 'package:p2p_mobile/features/requests/data/requests_repository.dart';
import 'package:p2p_mobile/features/requests/domain/my_limit.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/features/requests/presentation/labels.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show choose, fill, isEnabled, openFromHome, pumpApp, tapText;

final l10n = AppLocalizationsEn();

BorrowRequest borrow(
  BorrowStatus status, {
  List<Reason> reasons = const [],
  String? approvedLimit,
  bool canCancel = true,
  String asked = '200000.00',
  String? pledged,
  String? agreement,
  Payment? feePayment,
}) => BorrowRequest(
  feePayment: feePayment,
  agreement: agreement,
  pledged: pledged,
  id: 'b1',
  amount: '200000.00',
  askedAmount: asked,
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

LendRequest lend(
  LendStatus status, {
  List<Reason> reasons = const [],
  List<StaffQuestion> questions = const [],
}) => LendRequest(
  id: 'l1',
  amount: '100000.00',
  askedAmount: '100000.00',
  questions: questions,
  askedOn: DateTime(2026, 12, 22),
  reasons: reasons,
  canCancel: true,
  status: status,
  lowestGrade: 'B',
  longestTermMonths: 24,
  left: '100000.00',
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

  /// Not in [sent] either, for the same reason as [myLimit].
  List<T> _list<T extends MyRequest>() {
    if (error != null) throw error!;
    return mine.whereType<T>().toList();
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

  MyLimit? limit;
  MyLimit? limitAfterCheck;

  // Not in [sent]: the home screen asks for it each time.
  @override
  Future<MyLimit?> myLimit() async => limit;

  @override
  Future<MyLimit?> checkMyLimit() async =>
      limit = _do('check limit', limitAfterCheck);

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
  Future<List<BorrowRequest>> borrowRequests() async => _list();

  @override
  Future<List<LendRequest>> lendRequests() async => _list();

  @override
  Future<MyRequest> request(String kind, String id) async =>
      _do('open $kind $id', answer!);

  List<String>? files;

  @override
  Future<MyRequest> sendAnswer(
    MyRequest request,
    String text,
    List<String> filePaths,
  ) async {
    files = filePaths;
    return _do('answer: $text', answer!);
  }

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
    FakeMessages? messages,
  }) async {
    final fake = requests ?? FakeRequests();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: roles)),
      session: FakeSessionStore(token: 't'),
      requests: fake,
      messages: messages,
    );
    if (page != null) await openFromHome(tester, page);
    return fake;
  }

  Future<void> fillBorrow(
    WidgetTester tester, {
    String amount = '200000',
  }) async {
    await fill(tester, 'Amount (NPR)', amount);
    await choose(tester, 'Length in months', '12 months');
    await choose(tester, 'What is the loan for?', 'Home repair');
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

    // Back to the form keeps what was filled in.
    await tapText(tester, 'Change it');
    expect(find.text('Home repair'), findsOneWidget);
    expect(find.text('12 months'), findsOneWidget);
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
    expect(find.text('Good morning, Sita'), findsOneWidget);
  });

  testWidgets('borrow: limits are shown before anything is sent', (
    tester,
  ) async {
    final requests = await open(tester, page: 'Borrow');
    await tapText(tester, l10n.borrowConsent);
    await fillBorrow(tester, amount: '500000.01');
    await tapText(tester, 'See what it costs');
    expect(requests.sent, ['limits']);
    expect(find.text('What it costs'), findsNothing);
  });

  testWidgets('borrow: length and reason must be chosen', (tester) async {
    final requests = await open(tester, page: 'Borrow');
    await fill(tester, 'Amount (NPR)', '200000');
    await tapText(tester, l10n.borrowConsent);
    await tapText(tester, 'See what it costs');
    expect(requests.sent, ['limits']);
    expect(find.text(l10n.fieldRequired), findsNWidgets(2));
  });

  test('lengths stay within the limits of the platform', () {
    expect(monthOptions(l10n, 3, 36).keys, ['3', '6', '12', '24', '36']);
    expect(monthOptions(l10n, 6, 24).keys, ['6', '12', '24']);
    expect(monthOptions(l10n, 13, 18), {'18': '18 months'});
  });

  test('a reason is translated, one that was typed stays as it is', () {
    final ne = AppLocalizationsNe();
    expect(purposeText(ne, 'Home repair'), ne.purposeHome);
    expect(purposeText(ne, 'Tailoring machine'), 'Tailoring machine');
    // The server saves the English text, so both must stay the same.
    for (final MapEntry(:key, :value) in purposeOptions(l10n).entries) {
      expect(value, key);
    }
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
    await choose(tester, 'Longest loan you accept, in months', '24 months');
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

  testWidgets('a listed request shows what lenders promised', (tester) async {
    final requests = FakeRequests()
      ..mine = [borrow(BorrowStatus.listed, pledged: '175000.00')];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'Borrow request');
    expect(find.text('NPR 175,000 of NPR 200,000 promised'), findsOneWidget);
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

  const question = StaffQuestion(text: 'Where does the money come from?');

  /// Reading a real file needs real time.
  Future<void> addPdf(WidgetTester tester, int bytes) async {
    final folder = Directory.systemTemp.createTempSync();
    addTearDown(() => folder.deleteSync(recursive: true));
    FakePdfPicker.path = (File(
      '${folder.path}/a.pdf',
    )..writeAsBytesSync(List.filled(bytes, 0))).path;
    await tester.runAsync(() async {
      await tester.tap(find.text('PDF'));
      await Future<void>.delayed(const Duration(milliseconds: 50));
    });
    await tester.pumpAndSettle();
  }

  testWidgets('a question is answered with text and files', (tester) async {
    final requests = FakeRequests()
      ..mine = [
        lend(LendStatus.needsInfo, questions: [question]),
      ];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'We have a question');
    expect(find.text(question.text), findsOneWidget);
    await tapText(tester, 'Send answer');
    expect(requests.sent, isNot(contains(startsWith('answer'))));

    await fill(tester, 'Your answer', 'Savings');
    await addPdf(tester, 5 * 1024 * 1024 + 1);
    expect(find.text(l10n.errorFileSize), findsOneWidget);
    expect(find.text('File 1'), findsNothing);
    for (var i = 0; i < 3; i++) {
      await addPdf(tester, 10);
    }
    expect(find.text(l10n.errorFileSize), findsNothing);
    expect(find.text('File 3'), findsOneWidget);
    await addPdf(tester, 10); // The button is off now.
    expect(find.text('File 4'), findsNothing);
    await tester.tap(find.byTooltip('Remove file').first);
    await tester.pumpAndSettle();
    expect(find.text('File 3'), findsNothing);

    // What was typed and added survives a failed attempt.
    requests
      ..answer = lend(LendStatus.inReview)
      ..error = ApiException(400, '{"code": "file_type"}');
    await tapText(tester, 'Send answer');
    expect(find.text(l10n.errorFileType), findsOneWidget);
    expect(find.text('Savings'), findsOneWidget);
    requests
      ..error = null
      ..answer = lend(
        LendStatus.inReview,
        questions: [
          StaffQuestion(text: question.text, answer: 'Savings', files: 2),
        ],
      );
    await tapText(tester, 'Send answer');
    expect(requests.files, hasLength(2));
    expect(requests.sent, contains('answer: Savings'));
    expect(find.text('Our team is checking your request'), findsOneWidget);
    expect(find.text('Files added: 2'), findsOneWidget);
    expect(find.text('Send answer'), findsNothing);
  });

  testWidgets('a lower amount shows both amounts and the reason', (
    tester,
  ) async {
    final requests = FakeRequests()
      ..mine = [
        borrow(
          BorrowStatus.listed,
          asked: '300000.00',
          reasons: const [Reason(code: 'STAFF', text: 'Income is not enough')],
        ),
      ];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'Borrow request');
    expect(find.text('You asked for'), findsOneWidget);
    expect(find.text('NPR 300,000.00'), findsOneWidget);
    expect(find.text('NPR 200,000.00'), findsOneWidget);
    expect(find.text('Income is not enough'), findsOneWidget);
  });

  Message message(int id, String code, {bool isRead = false}) => Message(
    id: id,
    code: code,
    text: 'Plain English',
    sentOn: DateTime(2026, 12, 23),
    isRead: isRead,
    data: const {'amount': '50,000', 'asked': '60,000'},
    about: 'borrow',
    aboutId: 'b1',
  );

  testWidgets('messages: a count at home, and a tap opens the request', (
    tester,
  ) async {
    final messages = FakeMessages([
      message(3, 'borrow_approved_less'),
      message(2, 'something_new'),
      message(1, 'borrow_question', isRead: true),
    ]);
    final requests = FakeRequests()..answer = borrow(BorrowStatus.listed);
    await open(tester, requests: requests, messages: messages);
    expect(find.byTooltip('Messages: 2 new'), findsOneWidget);
    await openFromHome(tester, 'Messages');
    expect(messages.readUpTo, 3);
    expect(find.text('New'), findsNWidgets(2));
    expect(find.text('Plain English'), findsOneWidget);
    await tapText(
      tester,
      'Your borrow request is approved for NPR 50,000 of NPR 60,000.',
    );
    expect(requests.sent, contains('open borrow b1'));
    expect(find.text('Approved'), findsOneWidget);
    await tapText(tester, 'Back');
    await tapText(tester, 'Back');
    expect(find.text('2 new'), findsNothing);
  });

  testWidgets('messages: none yet, also without a role', (tester) async {
    await open(tester, page: 'Messages', roles: {});
    expect(find.text('You have no messages yet.'), findsOneWidget);
  });

  test('every message has a text in both languages', () {
    for (final code in [
      'borrow_filled',
      'borrow_expired',
      'pledge_filled',
      'pledge_returned',
      'borrow_unsigned',
      'borrow_sign',
      'pledge_sign',
      'borrow_signed',
      'pledge_signed',
      'borrow_fee',
      'borrow_paid',
      'borrow_refunded',
      'pledge_send',
      'pledge_lent',
      'pledge_failed',
      'pledge_refund',
      'pledge_refunded',
    ]) {
      for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
        expect(messageText(texts, message(1, code)), isNot('Plain English'));
      }
    }
    for (final kind in ['borrow', 'lend']) {
      for (final what in [
        'approved',
        'approved_less',
        'question',
        'declined',
      ]) {
        for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
          final text = messageText(texts, message(1, '${kind}_$what'));
          expect(text, isNot('Plain English'), reason: '$kind $what');
        }
      }
    }
  });

  testWidgets('only the parts for the user\'s roles are shown', (tester) async {
    await open(tester, roles: {'Borrower'});
    expect(find.byTooltip('Loans'), findsOneWidget);
    expect(find.text('Lending'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await open(tester, roles: {});
    expect(find.byTooltip('Requests'), findsNothing);
    expect(find.byTooltip('Borrow or lend'), findsNothing);
    expect(find.text(l10n.errorRole), findsOneWidget);
  });

  testWidgets('an ended session leads out of the requests', (tester) async {
    final requests = await open(tester, page: 'My requests');
    requests.error = ApiException(401, '{}');
    await tester.tap(find.byTooltip('Home'));
    await tester.pumpAndSettle();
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
        lend(LendStatus.needsInfo, questions: [question]),
      ];
    for (final page in [
      ne.borrowTitle,
      ne.lendTitle,
      ne.myRequests,
      ne.messagesTitle,
    ]) {
      await pumpApp(
        tester,
        FakeRepository(approved(hasPassword: true)),
        session: FakeSessionStore(token: 't'),
        requests: requests,
        messages: FakeMessages([message(1, 'borrow_approved_less')]),
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      await openFromHome(tester, page, ne);
      expect(tester.takeException(), isNull, reason: page);
      if (page == ne.myRequests) {
        await tester.ensureVisible(find.text(ne.statusInReview));
        await tapText(tester, ne.statusInReview);
        expect(find.text(ne.statusInReviewTitle), findsOneWidget);
        expect(tester.takeException(), isNull);
        await tapText(tester, ne.backButton);
        await tester.ensureVisible(find.text(ne.statusNeedsInfo));
        await tapText(tester, ne.statusNeedsInfo);
        await tester.ensureVisible(find.text(ne.sendAnswer));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      }
      await tester.pumpWidget(const SizedBox());
    }
  });
}
