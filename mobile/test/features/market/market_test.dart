import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/features/market/data/market_repository.dart';
import 'package:p2p_mobile/features/market/domain/market.dart';
import 'package:p2p_mobile/features/market/presentation/labels.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/features/money/domain/payment.dart';
import 'package:p2p_mobile/features/registration/presentation/error_text.dart';
import 'package:p2p_mobile/features/requests/domain/requests.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/l10n/app_localizations_ne.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show choose, fill, isEnabled, pumpApp, tapText;
import '../requests/requests_test.dart' show FakeRequests, lend;

final l10n = AppLocalizationsEn();

Listing listing({
  String id = 's1',
  String name = 'Sita',
  String left = '175000.00',
  bool fits = true,
  BorrowStatus stage = BorrowStatus.listed,
}) => Listing(
  id: id,
  firstName: name,
  purpose: 'Home repair',
  grade: 'A',
  amount: '200000.00',
  left: left,
  termMonths: 12,
  ratePct: '10.00',
  openUntil: DateTime(2026, 12, 31),
  stage: stage,
  fits: fits,
);

final _sita = listing();

const open25 = Offer(
  lowest: '1000.00',
  highest: '25000.00',
  limitedBy: (code: 'borrower_cap', text: 'x'),
);

Offer refusal(String code) => Offer(
  lowest: '0.00',
  highest: '0.00',
  problem: (code: code, text: 'Plain English'),
);

Pledge pledge({
  PledgeStatus status = PledgeStatus.active,
  BorrowStatus stage = BorrowStatus.listed,
  bool canCancel = true,
  String? agreement,
  Payment? payment,
}) => Pledge(
  payment: payment,
  agreement: agreement,
  id: 'p1',
  status: status,
  amount: '25000.00',
  pledgedOn: DateTime(2026, 12, 24),
  listing: listing(stage: stage),
  canCancel: canCancel,
);

class FakeMarket implements MarketRepository {
  List<Listing> all = [_sita];
  bool hasLendRequest = true;
  Offer offer = open25;
  List<Pledge> mine = [];
  Object? error;
  Pledge? answer;
  final sent = <String>[];
  ListingFilter? filter;

  T _do<T>(String name, T Function() value) {
    sent.add(name);
    if (error != null) throw error!;
    return value();
  }

  @override
  Future<Listings> listings(ListingFilter filter) async {
    this.filter = filter;
    return Listings(hasLendRequest: hasLendRequest, results: all);
  }

  @override
  Future<List<Listing>> matches(String lendRequestId) async => all;

  @override
  Future<ListingDetail> listing(String id) async => ListingDetail(
    listing: all.firstWhere((item) => item.id == id),
    monthlyAmount: '17583.18',
    totalInterest: '10998.16',
    strengths: const [
      Strength(code: 'R19', name: 'x', level: Level.strong),
      Strength(code: 'R21', name: 'x', level: Level.weak),
      Strength(code: 'R99', name: 'A new part', level: Level.unknown),
    ],
    offer: offer,
  );

  @override
  Future<Pledge> pledge(String listingId, String amount) async =>
      _do('pledge $listingId $amount', () => answer!);

  @override
  Future<List<Pledge>> pledges() async => mine;

  @override
  Future<Pledge> pledgeById(String id) async => _do('open $id', () => answer!);

  @override
  Future<Pledge> cancel(String id) async => _do('cancel $id', () => answer!);
}

void main() {
  Future<FakeMarket> open(
    WidgetTester tester, {
    String? page,
    FakeMarket? market,
    FakeRequests? requests,
    FakeMessages? messages,
    Set<String> roles = const {'Lender'},
  }) async {
    final fake = market ?? FakeMarket();
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true, roles: roles)),
      session: FakeSessionStore(token: 't'),
      requests: requests ?? FakeRequests(),
      messages: messages,
      market: fake,
    );
    if (page != null) await tapText(tester, page);
    return fake;
  }

  Future<void> openSita(WidgetTester tester) =>
      tapText(tester, 'Sita · Home repair');

  /// The last button in the dialog.
  Future<void> sayYes(WidgetTester tester, String label) async {
    await tester.tap(find.widgetWithText(TextButton, label).last);
    await tester.pumpAndSettle();
  }

  testWidgets('find a loan, read the risk, pledge', (tester) async {
    final market = await open(tester, page: 'Find loans');
    expect(find.text('NPR 200,000 · 12 months · 10%'), findsOneWidget);
    expect(find.text('NPR 175,000 still needed'), findsOneWidget);
    expect(find.text('Grade A'), findsOneWidget);
    await openSita(tester);
    expect(find.text('Credit score'), findsOneWidget);
    expect(find.text('Strong'), findsOneWidget);
    expect(find.text('Weak'), findsOneWidget);
    expect(find.text('A new part'), findsOneWidget);
    expect(find.text(l10n.pledgeRisk), findsOneWidget);
    expect(
      find.textContaining('Between NPR 1,000 and NPR 25,000'),
      findsOneWidget,
    );

    // Not without the tick, and not above the limit.
    expect(isEnabled(tester, 'Pledge'), isFalse);
    await tapText(tester, l10n.pledgeAccept);
    await fill(tester, 'Amount (NPR)', '25001');
    await tapText(tester, 'Pledge');
    expect(find.byType(AlertDialog), findsNothing);
    expect(find.textContaining(l10n.limitBorrower), findsOneWidget);

    await fill(tester, 'Amount (NPR)', '25000');
    await tapText(tester, 'Pledge');
    expect(find.text('Pledge NPR 25,000?'), findsOneWidget);
    await sayYes(tester, 'Go back');
    expect(market.sent, isEmpty);

    market.answer = pledge();
    await tapText(tester, 'Pledge');
    await sayYes(tester, 'Pledge');
    expect(market.sent, ['pledge s1 25000']);
    expect(find.text('Promised'), findsOneWidget);
    expect(find.text('NPR 25,000.00'), findsOneWidget);
  });

  testWidgets('too little may not be left for others', (tester) async {
    await open(
      tester,
      page: 'Find loans',
      market: FakeMarket()..all = [listing(left: '25500.00')],
    );
    await openSita(tester);
    await tapText(tester, l10n.pledgeAccept);
    await fill(tester, 'Amount (NPR)', '25000');
    await tapText(tester, 'Pledge');
    expect(find.text(l10n.limitRest('NPR 1,000')), findsOneWidget);
    expect(find.byType(AlertDialog), findsNothing);
  });

  testWidgets('someone else was quicker', (tester) async {
    final market = await open(tester, page: 'Find loans');
    await openSita(tester);
    await tapText(tester, l10n.pledgeAccept);
    await fill(tester, 'Amount (NPR)', '25000');
    market.error = ApiException(409, '{"code": "listing_full"}');
    await tapText(tester, 'Pledge');
    await sayYes(tester, 'Pledge');
    expect(find.text(l10n.errorListingFull), findsOneWidget);
    market.all = [];
    await tapText(tester, 'Go back');
    expect(find.text(l10n.noLoans), findsOneWidget);
  });

  testWidgets('without a lend request the app asks for one', (tester) async {
    final market = FakeMarket()
      ..hasLendRequest = false
      ..offer = refusal('lend_request_needed');
    await open(tester, page: 'Find loans', market: market);
    expect(find.text(l10n.needLendRequest), findsOneWidget);
    await openSita(tester);
    expect(find.text(l10n.errorLendRequestNeeded), findsOneWidget);
    expect(find.text('Pledge'), findsNothing);
    await tapText(tester, 'Make a lend request');
    expect(find.text('Lowest grade you accept'), findsOneWidget);
  });

  testWidgets('a loan that does not fit says so', (tester) async {
    final market = FakeMarket()
      ..all = [listing(fits: false)]
      ..offer = refusal('something_new');
    await open(tester, page: 'Find loans', market: market);
    expect(find.text('Does not fit your lend request'), findsOneWidget);
    await openSita(tester);
    expect(find.text('Plain English'), findsOneWidget);
  });

  testWidgets('the filter is sent to the server', (tester) async {
    final market = await open(tester, page: 'Find loans');
    await tapText(tester, 'Filter');
    await choose(tester, 'Grade', 'B or better: good');
    await choose(tester, 'Loan amount', 'Up to NPR 100,000');
    await choose(tester, 'Length', 'Up to 12 months');
    expect(market.filter, (lowestGrade: 'B', most: '100000', longest: 12));
    await choose(tester, 'Length', 'All');
    expect(market.filter, (lowestGrade: 'B', most: '100000', longest: null));
  });

  testWidgets('suggestions come from an open lend request', (tester) async {
    final requests = FakeRequests()..mine = [lend(LendStatus.open)];
    await open(tester, page: 'My requests', requests: requests);
    await tapText(tester, 'Lend request');
    expect(find.text('Not pledged yet'), findsOneWidget);
    requests.answer = lend(LendStatus.usedUp);
    await tapText(tester, 'Loans that fit');
    expect(find.text(l10n.suggestedLoansHelp), findsOneWidget);
    expect(find.text('Sita · Home repair'), findsOneWidget);
    await tapText(tester, 'Back');
    // The page reads the request again.
    expect(find.text(l10n.statusUsedUpHelp), findsOneWidget);
  });

  testWidgets('my pledges: open one and cancel it', (tester) async {
    final market = FakeMarket()..mine = [pledge()];
    await open(tester, page: 'My pledges', market: market);
    await tapText(tester, 'NPR 25,000.00');
    market
      ..answer = pledge(status: PledgeStatus.cancelled, canCancel: false)
      ..error = ApiException(409, '{"code": "cannot_cancel_pledge"}');
    await tapText(tester, 'Cancel pledge');
    await sayYes(tester, 'Cancel pledge');
    expect(find.text(l10n.errorCannotCancelPledge), findsOneWidget);
    market.error = null;
    await tapText(tester, 'Cancel pledge');
    await sayYes(tester, 'Cancel pledge');
    expect(find.text(l10n.pledgeCancelledHelp), findsOneWidget);
    expect(find.text('Cancel pledge'), findsNothing);
  });

  testWidgets('a message opens the pledge', (tester) async {
    final market = FakeMarket()
      ..answer = pledge(stage: BorrowStatus.signing, canCancel: false);
    await open(
      tester,
      market: market,
      messages: FakeMessages([
        Message(
          id: 1,
          code: 'pledge_filled',
          text: 'Plain English',
          sentOn: DateTime(2026, 12, 24),
          isRead: false,
          data: const {'amount': '25,000'},
          about: 'pledge',
          aboutId: 'p1',
        ),
      ]),
    );
    await tapText(tester, 'Messages');
    await tapText(tester, l10n.messagePledgeFilled('NPR 25,000'));
    expect(market.sent, ['open p1']);
    expect(find.text('Loan is full'), findsOneWidget);
    expect(find.text('Cancel pledge'), findsNothing);
  });

  testWidgets('borrowers do not see the marketplace', (tester) async {
    await open(tester, roles: {'Borrower'});
    expect(find.text('Find loans'), findsNothing);
    expect(find.text('My pledges'), findsNothing);
  });

  test('every code of the server has a text in both languages', () {
    for (final texts in [AppLocalizationsEn(), AppLocalizationsNe()]) {
      for (final code in [
        'lend_request_needed',
        'does_not_fit',
        'already_pledged',
        'listing_full',
        'listing_closed',
        'own_listing',
        'borrower_cap',
        'lend_request_left',
        'amount_left',
        'small_rest',
        'risk_not_accepted',
        'cannot_cancel_pledge',
        'purpose_number',
      ]) {
        expect(codeText(texts, code), isNotNull, reason: code);
      }
      for (final code in ['R19', 'R20', 'R21', 'R22', 'R23', 'R24', 'R25']) {
        final part = Strength(code: code, name: 'missing', level: Level.fair);
        expect(strengthText(texts, part), isNot('missing'), reason: code);
      }
    }
  });

  test('reads what the server sends', () {
    final json = {
      'id': 's1',
      'first_name': 'Sita',
      'purpose': 'Home repair',
      'grade': 'A',
      'amount': '200000.00',
      'left': '25000.00',
      'term_months': 12,
      'rate_pct': '10.00',
      'open_until': '2026-12-31',
      'stage': 'LISTED',
      'monthly_amount': '17583.18',
      'total_interest': '10998.16',
      'strengths': [
        {'code': 'R19', 'name': 'Credit score', 'level': 'STRONG'},
      ],
      'offer': {
        'lowest': '0.00',
        'highest': '0.00',
        'limited_by': null,
        'problem': {'code': 'listing_full', 'text': 'Full'},
      },
    };
    final detail = ListingDetail.fromJson(json);
    expect(detail.listing.left, '25000.00');
    expect(detail.strengths.single.level, Level.strong);
    expect(detail.offer.problem, (code: 'listing_full', text: 'Full'));
    expect(detail.offer.limitedBy, isNull);
  });

  testWidgets('screens fit a small phone in Nepali with large text', (
    tester,
  ) async {
    final ne = AppLocalizationsNe();
    for (final page in [ne.findLoans, ne.myPledges]) {
      await pumpApp(
        tester,
        FakeRepository(approved(hasPassword: true, roles: {'Lender'})),
        session: FakeSessionStore(token: 't'),
        requests: FakeRequests(),
        market: FakeMarket()
          ..all = [listing(fits: false)]
          ..mine = [pledge()],
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      await tester.ensureVisible(find.text(page));
      await tapText(tester, page);
      expect(tester.takeException(), isNull, reason: page);
      if (page == ne.findLoans) {
        await tester.ensureVisible(find.text(ne.filterTitle));
        await tapText(tester, ne.filterTitle);
        expect(tester.takeException(), isNull);
      }
      final item = find.text('Sita · ${ne.purposeHome}');
      await tester.ensureVisible(item);
      await tester.pumpAndSettle();
      await tester.tap(item);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull, reason: '$page, detail');
      await tester.pumpWidget(const SizedBox());
    }
  });
}
