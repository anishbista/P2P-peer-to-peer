/// Mirrors /api/loans/ and /api/lender/portfolio/ in docs/openapi.yaml. Money
/// stays text.
library;

DateTime? _date(Object? json) =>
    json == null ? null : DateTime.parse(json as String);

List<T> _list<T>(Object? json, T Function(Map<String, dynamic>) read) => [
  for (final item in json as List) read(item as Map<String, dynamic>),
];

enum LoanStatus {
  active('ACTIVE'),

  /// An instalment was not paid on its day.
  late('LATE'),

  /// Late for a long time.
  defaulted('DEFAULTED'),

  /// Counted as lost. The borrower still owes it and can still pay.
  writtenOff('WRITTEN_OFF'),
  closed('CLOSED');

  const LoanStatus(this.key);
  final String key;

  static LoanStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

enum InstalmentState {
  paid('PAID'),

  /// The bank has not confirmed the payment yet.
  underWay('UNDER_WAY'),
  late('LATE'),
  open('OPEN'),

  /// The whole loan was paid back before.
  notNeeded('NOT_NEEDED');

  const InstalmentState(this.key);
  final String key;

  static InstalmentState fromKey(String key) =>
      values.firstWhere((state) => state.key == key);
}

/// One line of the payment table.
class LoanInstalment {
  const LoanInstalment({
    required this.number,
    required this.dueDate,
    required this.amount,
    required this.state,
  });

  factory LoanInstalment.fromJson(Map<String, dynamic> json) => LoanInstalment(
    number: json['number'] as int,
    dueDate: DateTime.parse(json['due_date'] as String),
    amount: json['amount'] as String,
    state: InstalmentState.fromKey(json['state'] as String),
  );

  final int number;
  final DateTime dueDate;
  final String amount;
  final InstalmentState state;
}

/// The instalment to pay now, or the one that comes.
class NextPayment {
  const NextPayment({
    required this.number,
    required this.dueDate,
    required this.amount,
    required this.opensOn,
    required this.canPay,
    this.isLate = false,
  });

  factory NextPayment.fromJson(Map<String, dynamic> json) => NextPayment(
    number: json['number'] as int,
    dueDate: DateTime.parse(json['due_date'] as String),
    amount: json['amount'] as String,
    opensOn: DateTime.parse(json['opens_on'] as String),
    canPay: json['can_pay'] as bool,
    isLate: json['is_late'] as bool,
  );

  final int number;
  final DateTime dueDate;
  final String amount;

  /// The first day it can be paid.
  final DateTime opensOn;
  final bool canPay;
  final bool isLate;
}

/// A payment of the borrower that has arrived.
class Repayment {
  const Repayment({
    this.number,
    required this.paidOn,
    required this.amount,
    required this.interest,
  });

  factory Repayment.fromJson(Map<String, dynamic> json) => Repayment(
    number: json['number'] as int?,
    paidOn: DateTime.parse(json['paid_on'] as String),
    amount: json['amount'] as String,
    interest: json['interest'] as String,
  );

  /// Null: everything that was left, at once.
  final int? number;
  final DateTime paidOn;
  final String amount;

  /// The part of [amount] that is interest.
  final String interest;
}

/// A loan as its borrower sees it.
class MyLoan {
  const MyLoan({
    required this.id,
    required this.status,
    required this.amount,
    required this.ratePct,
    required this.termMonths,
    required this.purpose,
    required this.paidOutOn,
    this.closedOn,
    required this.paid,
    required this.left,
    this.next,
    this.underWay,
    this.failedBefore = false,
    this.canPayOff = false,
    this.paysOffFrom,
    this.instalments = const [],
    this.payments = const [],
  });

  factory MyLoan.fromJson(Map<String, dynamic> json) => MyLoan(
    id: json['id'] as String,
    status: LoanStatus.fromKey(json['status'] as String),
    amount: json['amount'] as String,
    ratePct: json['rate_pct'] as String,
    termMonths: json['term_months'] as int,
    purpose: json['purpose'] as String,
    paidOutOn: DateTime.parse(json['paid_out_on'] as String),
    closedOn: _date(json['closed_on']),
    paid: json['paid'] as String,
    left: json['left'] as String,
    next: json['next'] == null
        ? null
        : NextPayment.fromJson(json['next'] as Map<String, dynamic>),
    underWay: json['under_way'] as String?,
    failedBefore: json['failed_before'] as bool,
    canPayOff: json['can_pay_off'] as bool,
    paysOffFrom: _date(json['pays_off_from']),
    instalments: _list(json['instalments'], LoanInstalment.fromJson),
    payments: _list(json['payments'], Repayment.fromJson),
  );

  final String id;
  final LoanStatus status;
  final String amount;
  final String ratePct;
  final int termMonths;
  final String purpose;
  final DateTime paidOutOn;
  final DateTime? closedOn;

  /// Paid back so far, with interest.
  final String paid;

  /// Still to pay when each instalment is paid in turn.
  final String left;

  /// Null when closed, and for a moment after the payout.
  final NextPayment? next;

  /// The amount of a payment that the bank has not confirmed yet.
  final String? underWay;

  /// The last payment did not work.
  final bool failedBefore;

  /// Whether the whole loan can be paid back today, or else from which day on.
  final bool canPayOff;
  final DateTime? paysOffFrom;
  final List<LoanInstalment> instalments;

  /// The newest first.
  final List<Repayment> payments;
}

/// What closes a loan today.
class Payoff {
  const Payoff({
    required this.amount,
    required this.principal,
    required this.interest,
  });

  factory Payoff.fromJson(Map<String, dynamic> json) => Payoff(
    amount: json['amount'] as String,
    principal: json['principal'] as String,
    interest: json['interest'] as String,
  );

  final String amount;
  final String principal;

  /// Up to today only.
  final String interest;
}

/// The money of a lender, in one loan or in all of them.
class LentTotals {
  const LentTotals({
    required this.lent,
    required this.received,
    required this.interest,
    required this.toCome,
    required this.late,
    required this.lost,
  });

  factory LentTotals.fromJson(Map<String, dynamic> json) => LentTotals(
    lent: json['lent'] as String,
    received: json['received'] as String,
    interest: json['interest'] as String,
    toCome: json['to_come'] as String,
    late: json['late'] as String,
    lost: json['lost'] as String,
  );

  final String lent;
  final String received;

  /// The part of [received] that is interest.
  final String interest;

  /// If the borrower pays everything. Never a promise.
  final String toCome;

  /// The part of [toCome] that should have been here already.
  final String late;
  final String lost;
}

/// A lender's part of one payment of the borrower.
class ReceivedPart {
  const ReceivedPart({
    required this.paidOn,
    required this.amount,
    required this.interest,
    required this.hasArrived,
  });

  factory ReceivedPart.fromJson(Map<String, dynamic> json) => ReceivedPart(
    paidOn: DateTime.parse(json['paid_on'] as String),
    amount: json['amount'] as String,
    interest: json['interest'] as String,
    hasArrived: json['has_arrived'] as bool,
  );

  final DateTime paidOn;
  final String amount;
  final String interest;

  /// False: on its way to the lender's bank account.
  final bool hasArrived;
}

/// A loan as one of its lenders sees it.
class LentLoan {
  const LentLoan({
    required this.pledgeId,
    required this.status,
    required this.firstName,
    required this.purpose,
    required this.ratePct,
    required this.paidOutOn,
    this.closedOn,
    required this.totals,
    this.nextDate,
    this.nextAmount,
    this.received = const [],
  });

  factory LentLoan.fromJson(Map<String, dynamic> json) => LentLoan(
    pledgeId: json['pledge'] as String,
    status: LoanStatus.fromKey(json['status'] as String),
    firstName: json['first_name'] as String,
    purpose: json['purpose'] as String,
    ratePct: json['rate_pct'] as String,
    paidOutOn: DateTime.parse(json['paid_out_on'] as String),
    closedOn: _date(json['closed_on']),
    totals: LentTotals.fromJson(json['totals'] as Map<String, dynamic>),
    nextDate: _date(json['next_date']),
    nextAmount: json['next_amount'] as String?,
    received: _list(json['received'], ReceivedPart.fromJson),
  );

  final String pledgeId;
  final LoanStatus status;
  final String firstName;
  final String purpose;
  final String ratePct;
  final DateTime paidOutOn;
  final DateTime? closedOn;
  final LentTotals totals;

  /// The next payment of the borrower, and this lender's part of it.
  final DateTime? nextDate;
  final String? nextAmount;

  /// The newest first.
  final List<ReceivedPart> received;
}

class Portfolio {
  const Portfolio({required this.totals, this.loans = const []});

  factory Portfolio.fromJson(Map<String, dynamic> json) => Portfolio(
    totals: LentTotals.fromJson(json['totals'] as Map<String, dynamic>),
    loans: _list(json['loans'], LentLoan.fromJson),
  );

  final LentTotals totals;

  /// The newest first.
  final List<LentLoan> loans;
}
