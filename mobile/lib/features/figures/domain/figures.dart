/// Mirrors /api/platform-figures/ in docs/openapi.yaml. Money stays text.
library;

/// Late loans and losses of the whole platform on one day.
class Figures {
  const Figures({
    required this.asOf,
    required this.loans,
    required this.lent,
    required this.running,
    required this.stillOut,
    required this.lateLoans,
    required this.lateOut,
    this.latePct,
    required this.defaultedLoans,
    required this.writtenOffLoans,
    required this.lost,
    this.lostPct,
  });

  factory Figures.fromJson(Map<String, dynamic> json) => Figures(
    asOf: DateTime.parse(json['as_of'] as String),
    loans: json['loans'] as int,
    lent: json['lent'] as String,
    running: json['running'] as int,
    stillOut: json['still_out'] as String,
    lateLoans: json['late_loans'] as int,
    lateOut: json['late_out'] as String,
    latePct: json['late_pct'] as String?,
    defaultedLoans: json['defaulted_loans'] as int,
    writtenOffLoans: json['written_off_loans'] as int,
    lost: json['lost'] as String,
    lostPct: json['lost_pct'] as String?,
  );

  final DateTime asOf;

  /// Every loan that was ever paid out.
  final int loans;
  final String lent;
  final int running;

  /// Of the money lent in running loans.
  final String stillOut;
  final int lateLoans;

  /// All the money still out in late loans, and which part of [stillOut].
  final String lateOut;
  final String? latePct;

  /// Late for the longest time.
  final int defaultedLoans;
  final int writtenOffLoans;

  /// Written off and not paid back since, and which part of [lent].
  final String lost;
  final String? lostPct;
}

class PlatformFigures {
  const PlatformFigures({
    required this.now,
    required this.defaultAfterDays,
    this.months = const [],
  });

  factory PlatformFigures.fromJson(Map<String, dynamic> json) =>
      PlatformFigures(
        now: Figures.fromJson(json['now'] as Map<String, dynamic>),
        defaultAfterDays: json['default_after_days'] as int,
        months: [
          for (final item in json['months'] as List)
            Figures.fromJson(item as Map<String, dynamic>),
        ],
      );

  final Figures now;
  final int defaultAfterDays;

  /// As they were at the end of each month, the newest first.
  final List<Figures> months;
}
