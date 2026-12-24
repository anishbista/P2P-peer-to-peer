/// Mirrors the borrow and lend requests in docs/openapi.yaml. Money stays text.
library;

import '../../money/domain/payment.dart';

enum BorrowStatus {
  submitted('SUBMITTED'),
  inReview('IN_REVIEW'),
  needsInfo('NEEDS_INFO'),
  listed('LISTED'),
  signing('SIGNING'),
  funding('FUNDING'),
  paidOut('PAID_OUT'),
  declined('DECLINED'),
  cancelled('CANCELLED'),
  expired('EXPIRED'),
  refunded('REFUNDED');

  const BorrowStatus(this.key);
  final String key;

  static BorrowStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

enum LendStatus {
  submitted('SUBMITTED'),
  inReview('IN_REVIEW'),
  needsInfo('NEEDS_INFO'),
  open('OPEN'),
  usedUp('USED_UP'),
  declined('DECLINED'),
  cancelled('CANCELLED'),
  expired('EXPIRED');

  const LendStatus(this.key);
  final String key;

  static LendStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

/// Why a request was declined or needs a person.
class Reason {
  const Reason({
    required this.code,
    required this.text,
    this.limits = const [],
    this.unknown = false,
  });

  factory Reason.fromJson(Map<String, dynamic> json) => Reason(
    code: json['code'] as String,
    text: json['text'] as String,
    limits: [for (final item in json['limits'] as List) item as String],
    unknown: json['unknown'] as bool,
  );

  final String code;

  /// Plain English, for a code this version of the app does not know.
  final String text;

  /// The numbers in the text, in order.
  final List<String> limits;

  /// The platform had no information for this check.
  final bool unknown;
}

List<Reason> _reasons(Map<String, dynamic> json) => [
  for (final item in json['reasons'] as List)
    Reason.fromJson(item as Map<String, dynamic>),
];

/// What our team asked about a request, and the user's answer.
class StaffQuestion {
  const StaffQuestion({required this.text, this.answer = '', this.files = 0});

  factory StaffQuestion.fromJson(Map<String, dynamic> json) => StaffQuestion(
    text: json['text'] as String,
    answer: json['answer'] as String,
    files: json['files'] as int,
  );

  final String text;

  /// Empty until it is answered.
  final String answer;

  /// How many files were added. The files themselves stay on the server.
  final int files;
}

List<StaffQuestion> _questions(Map<String, dynamic> json) => [
  for (final item in json['questions'] as List)
    StaffQuestion.fromJson(item as Map<String, dynamic>),
];

class BorrowLimits {
  const BorrowLimits({
    required this.minAmount,
    required this.maxAmount,
    required this.minTermMonths,
    required this.maxTermMonths,
    required this.canAsk,
  });

  factory BorrowLimits.fromJson(Map<String, dynamic> json) => BorrowLimits(
    minAmount: json['min_amount'] as String,
    maxAmount: json['max_amount'] as String,
    minTermMonths: json['min_term_months'] as int,
    maxTermMonths: json['max_term_months'] as int,
    canAsk: json['can_ask'] as bool,
  );

  final String minAmount;
  final String maxAmount;
  final int minTermMonths;
  final int maxTermMonths;

  /// False while the user has as many open requests as allowed.
  final bool canAsk;
}

class LendLimits {
  const LendLimits({
    required this.minAmount,
    required this.maxAmount,
    required this.minTermMonths,
    required this.maxTermMonths,
    required this.openDays,
  });

  factory LendLimits.fromJson(Map<String, dynamic> json) => LendLimits(
    minAmount: json['min_amount'] as String,
    maxAmount: json['max_amount'] as String,
    minTermMonths: json['min_term_months'] as int,
    maxTermMonths: json['max_term_months'] as int,
    openDays: json['open_days'] as int,
  );

  final String minAmount;
  final String maxAmount;
  final int minTermMonths;
  final int maxTermMonths;
  final int openDays;
}

class BorrowDraft {
  const BorrowDraft({
    required this.amount,
    required this.termMonths,
    required this.purpose,
    required this.consent,
  });

  final String amount;
  final int termMonths;
  final String purpose;
  final bool consent;

  Map<String, dynamic> toJson() => {
    'amount': amount,
    'term_months': termMonths,
    'purpose': purpose,
    'consent': consent,
  };
}

/// What a loan would cost at the highest rate. From Mifos, through our server.
class LoanPreview {
  const LoanPreview({
    required this.amount,
    required this.termMonths,
    required this.ratePct,
    required this.monthlyAmount,
    required this.totalInterest,
    required this.feePct,
    required this.fee,
  });

  factory LoanPreview.fromJson(Map<String, dynamic> json) => LoanPreview(
    amount: json['amount'] as String,
    termMonths: json['term_months'] as int,
    ratePct: json['rate_pct'] as String,
    monthlyAmount: json['monthly_amount'] as String,
    totalInterest: json['total_interest'] as String,
    feePct: json['fee_pct'] as String,
    fee: json['fee'] as String,
  );

  final String amount;
  final int termMonths;
  final String ratePct;
  final String monthlyAmount;
  final String totalInterest;
  final String feePct;
  final String fee;
}

class LendDraft {
  const LendDraft({
    required this.amount,
    required this.lowestGrade,
    required this.longestTermMonths,
    required this.consent,
  });

  final String amount;
  final String lowestGrade;
  final int longestTermMonths;
  final bool consent;

  Map<String, dynamic> toJson() => {
    'amount': amount,
    'lowest_grade': lowestGrade,
    'longest_term_months': longestTermMonths,
    'consent': consent,
  };
}

/// What "My requests" needs from both kinds.
sealed class MyRequest {
  const MyRequest({
    required this.id,
    required this.amount,
    required this.askedAmount,
    required this.askedOn,
    required this.reasons,
    required this.questions,
    required this.canCancel,
  });

  final String id;
  final String amount;

  /// Our team may approve less than this.
  final String askedAmount;
  final DateTime askedOn;
  final List<Reason> reasons;

  /// Oldest first. Only the last one can be open.
  final List<StaffQuestion> questions;
  final bool canCancel;

  /// The question the user must answer now.
  StaffQuestion? get openQuestion;

  /// A check got no answer. The user can try again.
  bool get isUnfinished;
}

class BorrowRequest extends MyRequest {
  const BorrowRequest({
    required super.id,
    required super.amount,
    required super.askedAmount,
    required super.askedOn,
    required super.reasons,
    super.questions = const [],
    required super.canCancel,
    required this.status,
    required this.termMonths,
    required this.purpose,
    required this.fee,
    this.ratePct,
    this.monthlyAmount,
    this.totalInterest,
    this.grade,
    this.approvedLimit,
    this.pledged,
    this.openUntil,
    this.agreement,
    this.feePayment,
  });

  factory BorrowRequest.fromJson(Map<String, dynamic> json) => BorrowRequest(
    id: json['id'] as String,
    amount: json['amount'] as String,
    askedAmount: json['asked_amount'] as String,
    askedOn: DateTime.parse(json['asked_on'] as String),
    reasons: _reasons(json),
    questions: _questions(json),
    canCancel: json['can_cancel'] as bool,
    status: BorrowStatus.fromKey(json['status'] as String),
    termMonths: json['term_months'] as int,
    purpose: json['purpose'] as String,
    fee: json['fee'] as String,
    ratePct: json['rate_pct'] as String?,
    monthlyAmount: json['monthly_amount'] as String?,
    totalInterest: json['total_interest'] as String?,
    grade: json['grade'] as String?,
    approvedLimit: json['approved_limit'] as String?,
    pledged: json['pledged'] as String?,
    agreement: json['agreement'] as String?,
    feePayment: paymentFromJson(json['fee_payment']),
    openUntil: json['open_until'] == null
        ? null
        : DateTime.parse(json['open_until'] as String),
  );

  final BorrowStatus status;
  final int termMonths;
  final String purpose;
  final String fee;

  /// These are null until the checks are finished.
  final String? ratePct;
  final String? monthlyAmount;
  final String? totalInterest;
  final String? grade;

  /// "You can borrow up to ...". Only when the decision is yes.
  final String? approvedLimit;

  /// What lenders have promised, and the last day they can. Null before the
  /// request is listed.
  final String? pledged;
  final DateTime? openUntil;

  /// Id of the agreement. Null before the request is fully pledged.
  final String? agreement;

  /// Null until everyone has signed, or when there is no fee.
  final Payment? feePayment;

  @override
  bool get isUnfinished => status == BorrowStatus.submitted;

  @override
  StaffQuestion? get openQuestion =>
      status == BorrowStatus.needsInfo ? questions.last : null;
}

class LendRequest extends MyRequest {
  const LendRequest({
    required super.id,
    required super.amount,
    required super.askedAmount,
    required super.askedOn,
    required super.reasons,
    super.questions = const [],
    required super.canCancel,
    required this.status,
    required this.lowestGrade,
    required this.longestTermMonths,
    required this.left,
    this.openUntil,
  });

  factory LendRequest.fromJson(Map<String, dynamic> json) => LendRequest(
    id: json['id'] as String,
    amount: json['amount'] as String,
    askedAmount: json['asked_amount'] as String,
    askedOn: DateTime.parse(json['asked_on'] as String),
    reasons: _reasons(json),
    questions: _questions(json),
    canCancel: json['can_cancel'] as bool,
    status: LendStatus.fromKey(json['status'] as String),
    lowestGrade: json['lowest_grade'] as String,
    longestTermMonths: json['longest_term_months'] as int,
    left: json['left'] as String,
    openUntil: json['open_until'] == null
        ? null
        : DateTime.parse(json['open_until'] as String),
  );

  final LendStatus status;
  final String lowestGrade;
  final int longestTermMonths;

  /// What is not pledged yet.
  final String left;
  final DateTime? openUntil;

  @override
  bool get isUnfinished => status == LendStatus.submitted;

  @override
  StaffQuestion? get openQuestion =>
      status == LendStatus.needsInfo ? questions.last : null;
}
