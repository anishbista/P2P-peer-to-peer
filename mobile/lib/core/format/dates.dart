import 'package:flutter/widgets.dart';
import 'package:intl/intl.dart';
import 'package:nepali_utils/nepali_utils.dart';

/// A date in both calendars, the user's own first:
/// "23 Dec 2026 (8 Poush 2083 BS)", or in Nepali "८ पौष २०८३ (२३ डिसेम्बर २०२६)".
String bothDates(BuildContext context, DateTime date) {
  final isNepali = Localizations.localeOf(context).languageCode == 'ne';
  // Midday, so no time zone can move it to the next or previous day.
  final bs = DateTime.utc(
    date.year,
    date.month,
    date.day,
    6,
  ).toNepaliDateTime();
  final bsText = NepaliDateFormat(
    'd MMMM y',
    isNepali ? Language.nepali : Language.english,
  ).format(bs);
  final adText = DateFormat('d MMM y', isNepali ? 'ne' : 'en').format(date);
  return isNepali ? '$bsText ($adText)' : '$adText ($bsText BS)';
}
