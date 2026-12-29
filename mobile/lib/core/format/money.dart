/// Money arrives and stays as text. These helpers never use `double`.
library;

final _amount = RegExp(r'^(\d+)(?:\.(\d{1,2}))?$');

/// "17583.18" becomes "NPR 17,583.18".
String formatMoney(String amount) {
  final match = _amount.firstMatch(amount);
  if (match == null) return 'NPR $amount';
  final paisa = (match[2] ?? '').padRight(2, '0');
  return 'NPR ${_grouped(match[1]!)}.$paisa';
}

/// For limits: "500000.00" becomes "NPR 500,000". Paisa show only if there are any.
String formatRoundMoney(String amount) =>
    formatMoney(amount).replaceFirst(RegExp(r'\.00$'), '');

/// "10.00" becomes "10%", "12.50" becomes "12.5%".
String formatPercent(String value) =>
    '${value.contains('.') ? value.replaceFirst(RegExp(r'\.?0+$'), '') : value}%';

String _grouped(String digits) =>
    digits.replaceAllMapped(RegExp(r'\B(?=(\d{3})+$)'), (_) => ',');

/// The amount in paisa, for comparing. Null when it is not an amount.
BigInt? toPaisa(String amount) {
  final match = _amount.firstMatch(amount.trim());
  if (match == null) return null;
  return BigInt.parse('${match[1]}${(match[2] ?? '').padRight(2, '0')}');
}

/// The other way round: 1758318 becomes "17583.18".
String fromPaisa(BigInt paisa) {
  final digits = paisa.toString().padLeft(3, '0');
  final cut = digits.length - 2;
  return '${digits.substring(0, cut)}.${digits.substring(cut)}';
}

/// Whole percent, rounded down, so 100 means that really nothing is missing.
int percentOf(BigInt part, BigInt whole) =>
    whole == BigInt.zero ? 0 : (part * BigInt.from(100) ~/ whole).toInt();
