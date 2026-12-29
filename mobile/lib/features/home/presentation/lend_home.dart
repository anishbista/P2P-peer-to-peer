import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/platform/platform_settings.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/field_card.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/motion.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../loans/data/loans_repository.dart';
import '../../loans/domain/loans.dart';
import '../../loans/presentation/labels.dart';
import '../../loans/presentation/portfolio_screen.dart';
import '../../market/presentation/browse_screen.dart';
import '../../market/presentation/pledges_screen.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../requests/presentation/lend_screen.dart';
import '../data/amounts.dart';
import '../domain/home.dart';
import 'home_parts.dart';
import 'home_tab.dart';

/// Loans shown here. The others are under "See all".
const _shown = 3;

/// What a lender lent, what came back, and what may still come.
class LendHome extends ConsumerWidget {
  const LendHome({super.key, required this.onOpen, required this.onSeeLoans});
  final OpenPage onOpen;
  final VoidCallback onSeeLoans;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final portfolio = ref.watch(portfolioProvider);
    final value = portfolio.value;
    final sums = value == null ? null : LendSummary.of(value);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (value != null)
          RiseIn(order: 1, child: _mainCard(context, ref, value))
        else if (portfolio.error case final error?)
          FailedCard(
            error: error,
            onRetry: () => ref.invalidate(portfolioProvider),
          )
        else
          const LoadingCard(),
        const SizedBox(height: AppSpacing.s3),
        OpenRequestCard(isLending: true, onOpen: onOpen),
        if (value != null && sums != null && value.loans.isNotEmpty) ...[
          RiseIn(order: 2, child: _facts(context, ref, value.totals, sums)),
          const SizedBox(height: AppSpacing.s3),
        ],
        RiseIn(
          order: 3,
          child: TapCard(
            onTap: () => onOpen(const PledgesScreen()),
            child: Row(
              children: [
                const IconBadge(Icons.handshake_outlined),
                const SizedBox(width: AppSpacing.s3),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.myPledges,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        l10n.myPledgesHelp,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
                Icon(Icons.chevron_right, color: context.look.muted),
              ],
            ),
          ),
        ),
        const SizedBox(height: AppSpacing.s4),
        if (sums != null && sums.running.isNotEmpty) ...[
          ListHeading(l10n.lentLoans, onSeeAll: onSeeLoans),
          for (final (index, loan) in sums.running.take(_shown).indexed)
            RiseIn(
              order: 4 + index,
              child: Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s3),
                child: _LentCard(loan, onOpen: onOpen),
              ),
            ),
        ],
        if (value != null && isSome(value.totals.toCome))
          Notice(
            l10n.toComeRisk,
            icon: Icons.warning_amber,
            color: AppColors.warning,
            soft: AppColors.warningSoft,
          ),
      ],
    );
  }

  Widget _mainCard(BuildContext context, WidgetRef ref, Portfolio portfolio) {
    final l10n = AppLocalizations.of(context);
    void find() => onOpen(const BrowseScreen());
    final lend = OutlinedButton.icon(
      style: FieldCard.otherButton,
      onPressed: () => onOpen(const LendScreen()),
      icon: const Icon(Icons.add),
      label: Text(l10n.lendTitle, textAlign: TextAlign.center),
    );
    if (portfolio.loans.isEmpty) {
      return StartCard(
        icon: Icons.savings_outlined,
        title: l10n.startLendTitle,
        help: l10n.startLendHelp,
        button: l10n.findLoans,
        onTap: find,
        second: lend,
      );
    }
    return AmountCard(
      label: l10n.youHaveLent,
      amount: portfolio.totals.lent,
      help: l10n.receivedSoFar(
        ref.watch(homeMoneyProvider)(portfolio.totals.received),
      ),
      first: FilledButton(
        style: FieldCard.mainButton(context),
        onPressed: find,
        child: Text(l10n.findLoans, textAlign: TextAlign.center),
      ),
      second: lend,
    );
  }

  Widget _facts(
    BuildContext context,
    WidgetRef ref,
    LentTotals totals,
    LendSummary sums,
  ) {
    final l10n = AppLocalizations.of(context);
    final money = ref.watch(homeMoneyProvider);
    final today = ref.watch(platformSettingsProvider).value?.today;
    final toCome = FactCard(
      icon: Icons.hourglass_empty,
      label: l10n.totalToCome,
      value: money(totals.toCome),
      caption: isSome(totals.late)
          ? '${l10n.totalLate}: ${money(totals.late)}'
          : null,
      captionColor: AppColors.warning,
      onTap: onSeeLoans,
    );
    final others = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactCard(
          icon: Icons.trending_up,
          label: l10n.interestReceived,
          value: money(totals.interest),
          caption: isSome(totals.lost)
              ? '${l10n.totalLost}: ${money(totals.lost)}'
              : null,
          captionColor: AppColors.danger,
          onTap: onSeeLoans,
        ),
        if (sums.nextDate != null) ...[
          const SizedBox(height: AppSpacing.s3),
          toCome,
        ],
      ],
    );
    if ((sums.nextDate, sums.nextAmount) case (final date?, final amount?)) {
      final when = bothDates(context, date);
      final days = today == null ? null : daysBetween(today, date);
      return SideBySide(
        FactCard(
          icon: Icons.event_outlined,
          label: l10n.nextToCome,
          value: money(amount),
          caption: days == null
              ? when
              : days < 0
              ? '${l10n.loanLate}\n$when'
              : '${l10n.expectedInDays(days)}\n$when',
          captionColor: days != null && days < 0
              ? AppColors.warning
              : context.look.muted,
          isMain: true,
          onTap: onSeeLoans,
        ),
        others,
      );
    }
    return SideBySide(toCome, others);
  }
}

/// One loan of a lender, and how much of it came back.
class _LentCard extends ConsumerWidget {
  const _LentCard(this.loan, {required this.onOpen});
  final LentLoan loan;
  final OpenPage onOpen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final money = ref.watch(homeMoneyProvider);
    final status = lentText(l10n, loan);
    return TapCard(
      onTap: () => onOpen(LentLoanScreen(pledgeId: loan.pledgeId)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const IconBadge(Icons.savings_outlined),
              const SizedBox(width: AppSpacing.s3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${loan.firstName} · ${purposeText(l10n, loan.purpose)}',
                      style: text.titleMedium,
                    ),
                    Text(
                      '${l10n.totalLent}: ${money(loan.totals.lent)}',
                      style: text.bodySmall,
                    ),
                  ],
                ),
              ),
              Icon(Icons.chevron_right, color: context.look.muted),
            ],
          ),
          if (loan.status != LoanStatus.active)
            Padding(
              padding: const EdgeInsets.only(top: AppSpacing.s2),
              child: Align(
                alignment: Alignment.centerLeft,
                child: StatusBadge(status.colour, label: status.badge),
              ),
            ),
          const SizedBox(height: AppSpacing.s3),
          SegmentBar(done: backPercent(loan.totals) ~/ 10, of: 10),
          const SizedBox(height: AppSpacing.s1),
          Text(
            l10n.receivedSoFar(money(loan.totals.received)),
            style: text.bodySmall,
          ),
        ],
      ),
    );
  }
}
