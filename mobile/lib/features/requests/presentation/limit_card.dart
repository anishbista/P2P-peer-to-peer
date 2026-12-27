import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../market/domain/market.dart';
import '../../market/presentation/labels.dart';
import '../../registration/presentation/error_text.dart';
import '../data/requests_repository.dart';
import '../domain/my_limit.dart';
import 'borrow_screen.dart';
import 'labels.dart';
import 'limit_screen.dart';

/// On the home screen of a borrower: their score and how much they can borrow.
/// Before the first check it only offers the check.
class LimitCard extends ConsumerWidget {
  const LimitCard({super.key, required this.onOpen});

  /// Opens a page, and reads the limit again when it closes.
  final void Function(Widget page) onOpen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(l10n.myLimitTitle, style: text.titleMedium),
            const SizedBox(height: AppSpacing.s2),
            ...ref
                .watch(myLimitProvider)
                .when(
                  data: (limit) => limit == null
                      ? _offer(l10n)
                      : _result(context, l10n, limit),
                  loading: () => [const LinearProgressIndicator()],
                  error: (error, _) => [
                    Notice.error(errorText(l10n, error)),
                    TextButton(
                      onPressed: () => ref.invalidate(myLimitProvider),
                      child: Text(l10n.retryButton),
                    ),
                  ],
                ),
          ],
        ),
      ),
    );
  }

  List<Widget> _offer(AppLocalizations l10n) => [
    Text(l10n.myLimitHelp),
    const SizedBox(height: AppSpacing.s4),
    FilledButton(
      onPressed: () => onOpen(const LimitScreen()),
      child: Text(l10n.myLimitCheck),
    ),
  ];

  List<Widget> _result(
    BuildContext context,
    AppLocalizations l10n,
    MyLimit limit,
  ) {
    final text = Theme.of(context).textTheme;
    final most = limit.maxAmount;
    final notNow = limit.outcome == LimitOutcome.notNow;
    String parts(Level level) => [
      for (final part in limit.strengths)
        if (part.level == level) strengthText(l10n, part),
    ].join(', ');
    final helps = parts(Level.strong), better = parts(Level.weak);
    return [
      if (most != null) ...[
        Text(
          l10n.myLimitRange(
            formatRoundMoney(limit.minAmount),
            formatRoundMoney(most),
          ),
          style: text.headlineSmall?.copyWith(color: AppColors.primary),
        ),
        const SizedBox(height: AppSpacing.s1),
        Text(l10n.myLimitEstimate(limit.termMonths), style: text.bodySmall),
        const SizedBox(height: AppSpacing.s3),
      ],
      if (limit.outcome == LimitOutcome.teamChecks)
        Notice(l10n.myLimitTeam, icon: Icons.person_search_outlined),
      if (notNow) ...[
        Notice.error(l10n.myLimitNotNow),
        for (final reason in limit.reasons)
          Padding(
            padding: const EdgeInsets.only(bottom: AppSpacing.s2),
            child: Text(reasonText(l10n, reason)),
          ),
      ],
      _row(
        text,
        l10n.strengthR19,
        limit.score == null
            ? l10n.gradeNoHistory
            : l10n.myLimitScoreOf(limit.score!, limit.bestScore),
      ),
      for (final reason in limit.reasons)
        if ((reason.code, reason.limits) case ('R04', [final needed]))
          _row(text, l10n.myLimitScoreNeeded, needed),
      // Next to "not now" a good grade would only confuse.
      if (!notNow && limit.score != null)
        _row(text, l10n.gradeLabel, limit.grade),
      if (limit.monthlyRoom case final room? when !notNow)
        _row(text, l10n.myLimitRoom, formatRoundMoney(room)),
      const SizedBox(height: AppSpacing.s2),
      if (helps.isNotEmpty) Text(l10n.myLimitHelps(helps)),
      if (better.isNotEmpty) Text(l10n.myLimitBetter(better)),
      if (notNow) Text(l10n.myLimitTips),
      const SizedBox(height: AppSpacing.s3),
      Text(
        '${l10n.myLimitDates(bothDates(context, limit.checkedOn), bothDates(context, limit.validUntil))} ${l10n.myLimitPrivate}',
        style: text.bodySmall,
      ),
      const SizedBox(height: AppSpacing.s3),
      if (!notNow)
        FilledButton(
          onPressed: () => onOpen(const BorrowScreen()),
          child: Text(l10n.myLimitAsk),
        ),
      TextButton(
        onPressed: () => onOpen(const LimitScreen()),
        child: Text(l10n.myLimitAgain),
      ),
    ];
  }

  Widget _row(TextTheme text, String label, String value) => Padding(
    padding: const EdgeInsets.symmetric(vertical: AppSpacing.s1),
    child: Row(
      children: [
        Expanded(child: Text(label, style: text.bodySmall)),
        const SizedBox(width: AppSpacing.s3),
        Expanded(
          child: Text(value, textAlign: TextAlign.end, style: text.bodyLarge),
        ),
      ],
    ),
  );
}
