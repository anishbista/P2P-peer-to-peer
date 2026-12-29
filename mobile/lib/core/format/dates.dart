import 'package:flutter/widgets.dart';
import 'package:intl/intl.dart';
import 'package:nepali_utils/nepali_utils.dart';

/// A date in both calendars, the user's own first:
/// "23 Dec 2026 (8 Poush 2083 BS)", or in Nepali "८ पौष २०८३ (२३ डिसेम्बर २०२६)".
String bothDates(BuildContext context, DateTime date) {
  final (ad, bs) = _written(context, date, ad: 'd MMM y', bs: 'd MMMM y');
  return _isNepali(context) ? '$bs ($ad)' : '$ad ($bs BS)';
}

/// Today at the top of a page: "Tue, 29 Dec · 14 Poush".
String dayLine(BuildContext context, DateTime date) {
  final (ad, bs) = _written(context, date, ad: 'E, d MMM', bs: 'd MMMM');
  if (!_isNepali(context)) return '$ad · $bs';
  final (day, _) = _written(context, date, ad: 'EEEE', bs: 'd');
  final (month, _) = _written(context, date, ad: 'd MMM', bs: 'd');
  return '$day, $bs · $month';
}

/// A month in both calendars, the user's own first: ("Dec 2027", "Poush 2084 BS").
(String, String) bothMonths(BuildContext context, DateTime date) {
  final (ad, bs) = _written(context, date, ad: 'MMM y', bs: 'MMMM y');
  return _isNepali(context) ? (bs, ad) : (ad, '$bs BS');
}

/// Whole days from one date to another. Negative when [date] is over.
int daysBetween(DateTime from, DateTime date) => DateTime.utc(
  date.year,
  date.month,
  date.day,
).difference(DateTime.utc(from.year, from.month, from.day)).inDays;

bool _isNepali(BuildContext context) =>
    Localizations.localeOf(context).languageCode == 'ne';

(String, String) _written(
  BuildContext context,
  DateTime date, {
  required String ad,
  required String bs,
}) {
  final isNepali = _isNepali(context);
  // Midday, so no time zone can move it to the next or previous day.
  final nepali = DateTime.utc(
    date.year,
    date.month,
    date.day,
    6,
  ).toNepaliDateTime();
  return (
    DateFormat(ad, isNepali ? 'ne' : 'en').format(date),
    NepaliDateFormat(
      bs,
      isNepali ? Language.nepali : Language.english,
    ).format(nepali),
  );
}
