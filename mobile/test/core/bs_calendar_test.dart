import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nepali_utils/nepali_utils.dart';
import 'package:p2p_mobile/core/format/dates.dart';

/// The server writes dates into the agreement with seed/bs_calendar.json.
/// They must be the dates this app shows.
void main() {
  final json =
      jsonDecode(File('../seed/bs_calendar.json').readAsStringSync())
          as Map<String, dynamic>;

  test('the calendar of the server is the calendar of the app', () {
    var day = DateTime.parse('${json['first_day_ad']}T06:00:00Z');
    final years = json['days_in_months'] as Map<String, dynamic>;
    expect(years, hasLength(greaterThan(10)));
    for (final MapEntry(key: year, value: months) in years.entries) {
      for (final (index, days) in (months as List).cast<int>().indexed) {
        for (var number = 1; number <= days; number++) {
          final bs = day.toNepaliDateTime();
          expect(
            (bs.year, bs.month, bs.day),
            (int.parse(year), index + 1, number),
            reason: '$day',
          );
          day = day.add(const Duration(days: 1));
        }
      }
    }
  });

  testWidgets('the months have the same names', (tester) async {
    final english = (json['months_en'] as List).cast<String>();
    final nepali = (json['months_ne'] as List).cast<String>();
    for (final (language, names) in [('en', english), ('ne', nepali)]) {
      late BuildContext context;
      await tester.pumpWidget(
        MaterialApp(
          key: ValueKey(language),
          locale: Locale(language),
          supportedLocales: [Locale(language)],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          home: Builder(
            builder: (inner) {
              context = inner;
              return const SizedBox();
            },
          ),
        ),
      );
      await tester.pumpAndSettle();
      for (final (index, name) in names.indexed) {
        // The middle of each BS month of 2083.
        final day = DateTime(2026, 4 + index, 29);
        expect(bothDates(context, day), contains(' $name '));
      }
    }
  });
}
