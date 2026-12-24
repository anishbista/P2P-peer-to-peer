/// Mirrors /api/agreements/ in docs/openapi.yaml. Money stays text.
library;

import '../../requests/domain/requests.dart';

typedef Signer = ({int number, bool isMe, String? amount, DateTime? signedOn});

DateTime? _date(Object? value) =>
    value == null ? null : DateTime.parse(value as String);

/// The contract of one loan, as one of its signers sees it.
class Agreement {
  const Agreement({
    required this.id,
    required this.stage,
    required this.firstName,
    required this.amount,
    required this.signUntil,
    required this.isReady,
    required this.fingerprint,
    required this.myNumber,
    required this.canSign,
    required this.signers,
    this.signedOn,
    this.problem,
  });

  factory Agreement.fromJson(Map<String, dynamic> json) => Agreement(
    id: json['id'] as String,
    stage: BorrowStatus.fromKey(json['stage'] as String),
    firstName: json['first_name'] as String,
    amount: json['amount'] as String,
    signUntil: DateTime.parse(json['sign_until'] as String),
    isReady: json['is_ready'] as bool,
    fingerprint: json['fingerprint'] as String,
    myNumber: json['my_number'] as int,
    signedOn: _date(json['signed_on']),
    canSign: json['can_sign'] as bool,
    problem: switch (json['problem']) {
      {'code': final String code, 'text': final String text} => (
        code: code,
        text: text,
      ),
      _ => null,
    },
    signers: [
      for (final item in (json['signers'] as List).cast<Map<String, dynamic>>())
        (
          number: item['number'] as int,
          isMe: item['is_me'] as bool,
          amount: item['amount'] as String?,
          signedOn: _date(item['signed_on']),
        ),
    ],
  );

  final String id;
  final BorrowStatus stage;

  /// Of the borrower.
  final String firstName;
  final String amount;
  final DateTime signUntil;

  /// False until the server has made the file.
  final bool isReady;

  /// Of the exact file. It goes back to the server with the signature.
  final String fingerprint;

  /// 0 is the borrower. Lenders are 1, 2, 3.
  final int myNumber;

  /// Null until this person has signed.
  final DateTime? signedOn;
  final bool canSign;

  /// Why this person cannot sign now.
  final ({String code, String text})? problem;
  final List<Signer> signers;

  Signer get me => signers.firstWhere((signer) => signer.isMe);
}
