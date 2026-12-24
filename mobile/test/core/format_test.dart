import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/format/dates.dart';
import 'package:p2p_mobile/core/format/money.dart';

void main() {
  test('part of an amount, rounded down', () {
    expect(percentOf(toPaisa('199999.99')!, toPaisa('200000')!), 99);
    expect(percentOf(toPaisa('200000')!, toPaisa('200000')!), 100);
    expect(percentOf(BigInt.zero, BigInt.zero), 0);
  });

  test('money is grouped without losing a paisa', () {
    expect(formatMoney('17583.18'), 'NPR 17,583.18');
    expect(formatMoney('4000'), 'NPR 4,000.00');
    expect(formatMoney('999.5'), 'NPR 999.50');
    expect(formatMoney('123456789012.99'), 'NPR 123,456,789,012.99');
    expect(formatRoundMoney('500000.00'), 'NPR 500,000');
    expect(formatRoundMoney('500000.10'), 'NPR 500,000.10');
    expect(formatPercent('10.00'), '10%');
    expect(formatPercent('12.50'), '12.5%');
    expect(formatPercent('10'), '10%');
    expect(toPaisa('500000.01')! > toPaisa('500000')!, isTrue);
    expect(
      [toPaisa('abc'), toPaisa('1.234'), toPaisa('-5')],
      [null, null, null],
    );
  });

  testWidgets('dates show both calendars', (tester) async {
    // Well-known days: the start of the years 2081 and 2080, and one before 1986,
    // when Nepal's clock was changed.
    for (final (language, date, expected) in [
      ('en', DateTime(2024, 4, 13), '13 Apr 2024 (1 Baishakh 2081 BS)'),
      ('en', DateTime(2023, 4, 14), '14 Apr 2023 (1 Baishakh 2080 BS)'),
      ('en', DateTime(1980, 4, 13), '13 Apr 1980 (1 Baishakh 2037 BS)'),
      ('ne', DateTime(2024, 4, 13), '१ बैशाख २०८१ (१३ अप्रिल २०२४)'),
    ]) {
      late String text;
      await tester.pumpWidget(
        MaterialApp(
          key: UniqueKey(),
          locale: Locale(language),
          supportedLocales: const [Locale('en'), Locale('ne')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          home: Builder(
            builder: (context) {
              text = bothDates(context, date);
              return const SizedBox();
            },
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(text, expected);
    }
  });
}
