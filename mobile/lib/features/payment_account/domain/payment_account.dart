/// Mirrors MyPaymentAccount in docs/openapi.yaml.
library;

/// Where the money of this person comes from and goes to. Only the end of the
/// number is known here.
class PaymentAccount {
  const PaymentAccount({
    required this.provider,
    required this.ending,
    required this.holder,
  });

  factory PaymentAccount.fromJson(Map<String, dynamic> json) => PaymentAccount(
    provider: json['provider'] as String,
    ending: json['ending'] as String,
    holder: json['holder'] as String,
  );

  /// The name of the bank.
  final String provider;
  final String ending;
  final String holder;
}

class MyPaymentAccount {
  const MyPaymentAccount({
    this.account,
    required this.holder,
    required this.banks,
  });

  factory MyPaymentAccount.fromJson(Map<String, dynamic> json) =>
      MyPaymentAccount(
        account: json['account'] == null
            ? null
            : PaymentAccount.fromJson(json['account'] as Map<String, dynamic>),
        holder: json['holder'] as String,
        banks: {
          for (final bank in json['banks'] as List)
            (bank as Map)['code'] as String: bank['name'] as String,
        },
      );

  /// Null: none was added yet.
  final PaymentAccount? account;

  /// The name on the ID. The account must be in this name.
  final String holder;

  /// Code to name of the banks to choose from.
  final Map<String, String> banks;
}
