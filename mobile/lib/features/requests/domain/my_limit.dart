import '../../market/domain/market.dart';
import 'requests.dart';

enum LimitOutcome {
  ready('READY'),
  teamChecks('TEAM_CHECKS'),
  notNow('NOT_NOW');

  const LimitOutcome(this.key);
  final String key;

  static LimitOutcome fromKey(String key) =>
      values.firstWhere((outcome) => outcome.key == key);
}

/// What borrowers see about themselves before they ask for a loan. An
/// estimate: every request is still decided on its own. Money stays text.
class MyLimit {
  const MyLimit({
    required this.outcome,
    required this.minAmount,
    this.maxAmount,
    required this.termMonths,
    this.monthlyRoom,
    this.score,
    required this.bestScore,
    required this.grade,
    this.strengths = const [],
    this.reasons = const [],
    required this.checkedOn,
    required this.validUntil,
  });

  factory MyLimit.fromJson(Map<String, dynamic> json) => MyLimit(
    outcome: LimitOutcome.fromKey(json['outcome'] as String),
    minAmount: json['min_amount'] as String,
    maxAmount: json['max_amount'] as String?,
    termMonths: json['term_months'] as int,
    monthlyRoom: json['monthly_room'] as String?,
    score: json['score'] as int?,
    bestScore: json['best_score'] as int,
    grade: json['grade'] as String,
    strengths: [
      for (final item in json['strengths'] as List)
        Strength.fromJson(item as Map<String, dynamic>),
    ],
    reasons: [
      for (final item in json['reasons'] as List)
        Reason.fromJson(item as Map<String, dynamic>),
    ],
    checkedOn: DateTime.parse(json['checked_on'] as String),
    validUntil: DateTime.parse(json['valid_until'] as String),
  );

  final LimitOutcome outcome;
  final String minAmount;

  /// Null when there is no limit to show.
  final String? maxAmount;
  final int termMonths;
  final String? monthlyRoom;

  /// Null without a credit history.
  final int? score;
  final int bestScore;
  final String grade;
  final List<Strength> strengths;
  final List<Reason> reasons;
  final DateTime checkedOn;
  final DateTime validUntil;
}
