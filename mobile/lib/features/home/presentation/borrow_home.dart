import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/platform/platform_settings.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/field_card.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/motion.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../loans/data/loans_repository.dart';
import '../../loans/domain/loans.dart';
import '../../loans/presentation/labels.dart';
import '../../loans/presentation/loans_screen.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/domain/my_limit.dart';
import '../../requests/presentation/borrow_screen.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../requests/presentation/limit_screen.dart';
import '../data/amounts.dart';
import '../domain/home.dart';
import 'home_parts.dart';
import 'home_tab.dart';

/// Loans shown here. The others are under "See all".
const _shown = 3;

/// What a borrower owes, what comes next, and how much they can borrow.
class BorrowHome extends ConsumerWidget {
  const BorrowHome({super.key, required this.onOpen, required this.onSeeLoans});
  final OpenPage onOpen;
  final VoidCallback onSeeLoans;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loans = ref.watch(loansProvider);
    final sums = switch (loans) {
      AsyncValue(:final value?) => BorrowSummary.of(value),
      _ => null,
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (sums != null)
          RiseIn(order: 1, child: _mainCard(context, sums))
        else if (loans.error case final error?)
          FailedCard(error: error, onRetry: () => ref.invalidate(loansProvider))
        else
          const LoadingCard(),
        const SizedBox(height: AppSpacing.s3),
        OpenRequestCard(isLending: false, onOpen: onOpen),
        if (sums != null && sums.running.isNotEmpty) ...[
          RiseIn(order: 2, child: _facts(context, ref, sums)),
          const SizedBox(height: AppSpacing.s4),
          ListHeading(
            AppLocalizations.of(context).myLoans,
            onSeeAll: onSeeLoans,
          ),
          for (final (index, loan) in sums.running.take(_shown).indexed)
            RiseIn(
              order: 3 + index,
              child: Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s3),
                child: _LoanCard(loan, onOpen: onOpen),
              ),
            ),
        ],
        RiseIn(order: 4, child: _LimitBanner(onOpen: onOpen)),
      ],
    );
  }

  Widget _mainCard(BuildContext context, BorrowSummary sums) {
    final l10n = AppLocalizations.of(context);
    void borrow() => onOpen(const BorrowScreen());
    if (sums.running.isEmpty) {
      return StartCard(
        icon: sums.hadLoans
            ? Icons.celebration_outlined
            : Icons.account_balance_wallet_outlined,
        title: sums.hadLoans ? l10n.allPaidTitle : l10n.startBorrowTitle,
        help: sums.hadLoans ? l10n.allPaidHelp : l10n.startBorrowHelp,
        button: l10n.myLimitAsk,
        onTap: borrow,
      );
    }
    final next = sums.next;
    final loan = next?.loan ?? sums.onItsWay ?? sums.running.first;
    return AmountCard(
      label: l10n.leftToPay,
      amount: sums.isWaitingForTable ? null : fromPaisa(sums.left),
      help: sums.isWaitingForTable
          ? l10n.loanTableNotReady
          : l10n.paidBackPercent(sums.percent),
      first: FilledButton(
        style: FieldCard.mainButton(context),
        onPressed: () => onOpen(LoanScreen(id: loan.id)),
        child: Text(
          next != null && next.payment.canPay ? l10n.payNowShort : l10n.seeLoan,
          textAlign: TextAlign.center,
        ),
      ),
      second: OutlinedButton.icon(
        style: FieldCard.otherButton,
        onPressed: borrow,
        icon: const Icon(Icons.add),
        label: Text(l10n.borrowTitle, textAlign: TextAlign.center),
      ),
    );
  }

  Widget _facts(BuildContext context, WidgetRef ref, BorrowSummary sums) {
    final l10n = AppLocalizations.of(context);
    final money = ref.watch(homeMoneyProvider);
    final today = ref.watch(platformSettingsProvider).value?.today;
    final count = sums.running.length;
    final running = FactCard(
      icon: Icons.account_balance_wallet_outlined,
      label: l10n.runningLoans(count),
      value: '$count',
      onTap: onSeeLoans,
    );
    final last = sums.lastPayment;
    final others = last == null
        ? running
        : Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              running,
              const SizedBox(height: AppSpacing.s3),
              Builder(
                builder: (context) {
                  final (own, other) = bothMonths(context, last);
                  return FactCard(
                    icon: Icons.flag_outlined,
                    label: l10n.lastPayment,
                    value: own,
                    caption: other,
                    onTap: onSeeLoans,
                  );
                },
              ),
            ],
          );

    final next = sums.next;
    final onItsWay = sums.onItsWay;
    if (next != null) {
      final due = next.payment.dueDate;
      final when = bothDates(context, due);
      return SideBySide(
        FactCard(
          icon: Icons.event_outlined,
          label: l10n.nextPayment,
          value: money(next.payment.amount),
          // Late is orange, never red: reminders stay polite.
          caption: next.payment.isLate
              ? '${l10n.loanLate}\n$when'
              : today == null
              ? when
              : '${l10n.dueInDays(daysBetween(today, due))}\n$when',
          captionColor: next.payment.isLate
              ? AppColors.warning
              : context.look.muted,
          isMain: true,
          onTap: () => onOpen(LoanScreen(id: next.loan.id)),
        ),
        others,
      );
    }
    if (onItsWay != null) {
      return SideBySide(
        FactCard(
          icon: Icons.schedule,
          label: l10n.nextPayment,
          value: money(onItsWay.underWay!),
          caption: l10n.instalmentUnderWay,
          captionColor: AppColors.warning,
          isMain: true,
          onTap: () => onOpen(LoanScreen(id: onItsWay.id)),
        ),
        others,
      );
    }
    return others;
  }
}

/// One loan: what is left, and one part of the bar for each instalment.
class _LoanCard extends ConsumerWidget {
  const _LoanCard(this.loan, {required this.onOpen});
  final MyLoan loan;
  final OpenPage onOpen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final money = ref.watch(homeMoneyProvider);
    final status = loanText(l10n, loan);
    final done = instalmentsDone(loan), all = loan.instalments.length;
    return TapCard(
      onTap: () => onOpen(LoanScreen(id: loan.id)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const IconBadge(Icons.payments_outlined),
              const SizedBox(width: AppSpacing.s3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      purposeText(l10n, loan.purpose),
                      style: text.titleMedium,
                    ),
                    if (all > 0)
                      Text(
                        '${l10n.leftToPay}: ${money(loan.left)}',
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
          if (all > 0) ...[
            const SizedBox(height: AppSpacing.s3),
            SegmentBar(done: done, of: all),
            const SizedBox(height: AppSpacing.s1),
            Text(l10n.instalmentsPaid(done, all), style: text.bodySmall),
          ],
        ],
      ),
    );
  }
}

/// How much the borrower may borrow, or the offer to find out.
class _LimitBanner extends ConsumerWidget {
  const _LimitBanner({required this.onOpen});
  final OpenPage onOpen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final money = ref.watch(homeMoneyProvider);
    final value = ref.watch(myLimitProvider);
    if (value.isLoading && !value.hasValue) return const SizedBox.shrink();
    final limit = value.value;
    final most = limit?.maxAmount;
    final (title, help, button) = switch (limit) {
      MyLimit(outcome: LimitOutcome.notNow) => (
        l10n.myLimitNotNow,
        l10n.myLimitTips,
        l10n.seeDetails,
      ),
      MyLimit() when most != null => (
        l10n.limitUpTo(money(most).replaceFirst(RegExp(r'\.00$'), '')),
        l10n.limitNote,
        l10n.seeDetails,
      ),
      MyLimit() => (l10n.myLimitTitle, l10n.myLimitTeam, l10n.seeDetails),
      null => (
        l10n.myLimitTitle,
        l10n.myLimitHelp,
        value.hasError ? l10n.seeDetails : l10n.myLimitCheck,
      ),
    };
    final text = Theme.of(context).textTheme;
    return FieldCard(
      padding: const EdgeInsets.all(AppSpacing.s4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(title, style: text.titleMedium?.copyWith(color: Colors.white)),
          const SizedBox(height: AppSpacing.s1),
          Text(
            help,
            style: text.bodySmall?.copyWith(
              color: Colors.white.withValues(alpha: 0.8),
            ),
          ),
          const SizedBox(height: AppSpacing.s3),
          OutlinedButton(
            style: FieldCard.otherButton,
            // Without a check there is nothing to see yet.
            onPressed: () => onOpen(
              limit == null && !value.hasError
                  ? const LimitScreen()
                  : const MyLimitScreen(),
            ),
            child: Text(button, textAlign: TextAlign.center),
          ),
        ],
      ),
    );
  }
}
