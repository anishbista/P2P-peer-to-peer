/// Mirrors Payment in docs/openapi.yaml. Money stays text.
library;

enum PaymentStatus {
  /// The person has to press "Send".
  due('DUE'),

  /// The bank or wallet has not confirmed it yet.
  asked('ASKED'),
  done('DONE'),
  failed('FAILED'),

  /// Not needed any more. No money moved.
  dropped('DROPPED'),
  refunding('REFUNDING'),
  refunded('REFUNDED');

  const PaymentStatus(this.key);
  final String key;

  static PaymentStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

/// How far the fee of a borrower, or the share of a lender, is.
class Payment {
  const Payment({
    required this.status,
    required this.amount,
    this.payUntil,
    this.canPay = false,
    this.failedBefore = false,
  });

  factory Payment.fromJson(Map<String, dynamic> json) => Payment(
    status: PaymentStatus.fromKey(json['status'] as String),
    amount: json['amount'] as String,
    payUntil: json['pay_until'] == null
        ? null
        : DateTime.parse(json['pay_until'] as String),
    canPay: json['can_pay'] as bool,
    failedBefore: json['failed_before'] as bool,
  );

  final PaymentStatus status;
  final String amount;
  final DateTime? payUntil;
  final bool canPay;

  /// The last try did not work, and there is another one.
  final bool failedBefore;
}

/// Null when there is nothing to pay yet.
Payment? paymentFromJson(Object? json) =>
    json == null ? null : Payment.fromJson(json as Map<String, dynamic>);
