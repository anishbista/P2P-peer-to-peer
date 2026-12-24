/// Mirrors listings and pledges in docs/openapi.yaml. Money stays text.
library;

import '../../money/domain/payment.dart';
import '../../requests/domain/requests.dart';

/// What lenders may know about a loan that looks for lenders.
class Listing {
  const Listing({
    required this.id,
    required this.firstName,
    required this.purpose,
    required this.grade,
    required this.amount,
    required this.left,
    required this.termMonths,
    required this.ratePct,
    required this.openUntil,
    required this.stage,
    this.fits = true,
  });

  factory Listing.fromJson(Map<String, dynamic> json) => Listing(
    id: json['id'] as String,
    firstName: json['first_name'] as String,
    purpose: json['purpose'] as String,
    grade: json['grade'] as String,
    amount: json['amount'] as String,
    left: json['left'] as String,
    termMonths: json['term_months'] as int,
    ratePct: json['rate_pct'] as String,
    openUntil: DateTime.parse(json['open_until'] as String),
    stage: BorrowStatus.fromKey(json['stage'] as String),
    fits: json['fits'] as bool? ?? true,
  );

  final String id;
  final String firstName;
  final String purpose;
  final String grade;
  final String amount;

  /// What is not pledged yet.
  final String left;
  final int termMonths;
  final String ratePct;
  final DateTime openUntil;
  final BorrowStatus stage;

  /// False when it fits no open lend request of this lender. Only lists know it.
  final bool fits;
}

/// Loans open for lenders, and whether this lender can pledge at all.
class Listings {
  const Listings({required this.hasLendRequest, required this.results});

  factory Listings.fromJson(Map<String, dynamic> json) => Listings(
    hasLendRequest: json['has_lend_request'] as bool,
    results: listingsFromJson(json),
  );

  final bool hasLendRequest;
  final List<Listing> results;
}

List<Listing> listingsFromJson(Map<String, dynamic> json) => [
  for (final item in json['results'] as List)
    Listing.fromJson(item as Map<String, dynamic>),
];

/// Null means: all. A record, so the same filter is asked for only once.
typedef ListingFilter = ({String? lowestGrade, String? most, int? longest});

enum Level {
  strong('STRONG'),
  fair('FAIR'),
  weak('WEAK'),
  unknown('UNKNOWN');

  const Level(this.key);
  final String key;

  static Level fromKey(String key) =>
      values.firstWhere((level) => level.key == key, orElse: () => unknown);
}

/// One part of the score, in words.
class Strength {
  const Strength({required this.code, required this.name, required this.level});

  factory Strength.fromJson(Map<String, dynamic> json) => Strength(
    code: json['code'] as String,
    name: json['name'] as String,
    level: Level.fromKey(json['level'] as String),
  );

  final String code;

  /// Plain English, for a code this version of the app does not know.
  final String name;
  final Level level;
}

typedef Problem = ({String code, String text});

Problem? _problem(Object? json) => switch (json) {
  {'code': final String code, 'text': final String text} => (
    code: code,
    text: text,
  ),
  _ => null,
};

/// What this lender may pledge now.
class Offer {
  const Offer({
    required this.lowest,
    required this.highest,
    this.limitedBy,
    this.problem,
  });

  factory Offer.fromJson(Map<String, dynamic> json) => Offer(
    lowest: json['lowest'] as String,
    highest: json['highest'] as String,
    limitedBy: _problem(json['limited_by']),
    problem: _problem(json['problem']),
  );

  final String lowest;
  final String highest;

  /// Why not more than [highest].
  final Problem? limitedBy;

  /// Why nothing at all.
  final Problem? problem;
}

class ListingDetail {
  const ListingDetail({
    required this.listing,
    required this.monthlyAmount,
    required this.totalInterest,
    required this.strengths,
    required this.offer,
  });

  factory ListingDetail.fromJson(Map<String, dynamic> json) => ListingDetail(
    listing: Listing.fromJson(json),
    monthlyAmount: json['monthly_amount'] as String,
    totalInterest: json['total_interest'] as String,
    strengths: [
      for (final item in json['strengths'] as List)
        Strength.fromJson(item as Map<String, dynamic>),
    ],
    offer: Offer.fromJson(json['offer'] as Map<String, dynamic>),
  );

  final Listing listing;
  final String monthlyAmount;
  final String totalInterest;
  final List<Strength> strengths;
  final Offer offer;
}

enum PledgeStatus {
  active('ACTIVE'),
  cancelled('CANCELLED'),
  returned('RETURNED'),
  lent('LENT');

  const PledgeStatus(this.key);
  final String key;

  static PledgeStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

/// A promise for one loan. No money moves.
class Pledge {
  const Pledge({
    required this.id,
    required this.status,
    required this.amount,
    required this.pledgedOn,
    required this.listing,
    required this.canCancel,
    this.agreement,
    this.payment,
  });

  factory Pledge.fromJson(Map<String, dynamic> json) => Pledge(
    id: json['id'] as String,
    status: PledgeStatus.fromKey(json['status'] as String),
    amount: json['amount'] as String,
    pledgedOn: DateTime.parse(json['pledged_on'] as String),
    listing: Listing.fromJson(json['listing'] as Map<String, dynamic>),
    canCancel: json['can_cancel'] as bool,
    agreement: json['agreement'] as String?,
    payment: paymentFromJson(json['payment']),
  );

  final String id;
  final PledgeStatus status;
  final String amount;
  final DateTime pledgedOn;
  final Listing listing;
  final bool canCancel;

  /// Id of the agreement. Null before the loan is full.
  final String? agreement;

  /// Null until this lender is asked to send their share.
  final Payment? payment;
}
