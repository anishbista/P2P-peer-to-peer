import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../requests/presentation/requests_page.dart';
import '../data/loans_repository.dart';
import '../domain/loans.dart';
import 'labels.dart';
import 'loan_tile.dart';
import 'money_lines.dart';

const _icon = Icons.savings_outlined;

/// "My earnings": what a lender lent, got back, and may still get.
class PortfolioScreen extends ConsumerWidget {
  const PortfolioScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(portfolioProvider),
        icon: _icon,
        title: l10n.myEarnings,
        onRetry: () => ref.invalidate(portfolioProvider),
        data: (portfolio) => SheetPage(
          hero: PageHeading(
            icon: _icon,
            title: l10n.myEarnings,
            help: l10n.myEarningsHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (portfolio.loans.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noLentLoans, textAlign: TextAlign.center),
                )
              else ...[
                _Totals(portfolio.totals),
                FormSection(l10n.lentLoans),
                for (final loan in portfolio.loans) _tile(context, l10n, loan),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _tile(BuildContext context, AppLocalizations l10n, LentLoan loan) {
    final status = lentText(l10n, loan);
    return LoanTile(
      icon: _icon,
      title: '${loan.firstName} · ${purposeText(l10n, loan.purpose)}',
      amount: formatMoney(loan.totals.lent),
      help: l10n.receivedSoFar(formatMoney(loan.totals.received)),
      badge: status.badge,
      colour: status.colour,
      onTap: () => openPage(context, LentLoanScreen(pledgeId: loan.pledgeId)),
    );
  }
}

/// The six numbers, and what "still to come" does not mean.
class _Totals extends StatelessWidget {
  const _Totals(this.totals);
  final LentTotals totals;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        DetailCard([
          (l10n.totalLent, formatMoney(totals.lent)),
          (l10n.totalReceived, formatMoney(totals.received)),
          (l10n.totalInterestEarned, formatMoney(totals.interest)),
          (l10n.totalToCome, formatMoney(totals.toCome)),
          (l10n.totalLate, formatMoney(totals.late)),
          (l10n.totalLost, formatMoney(totals.lost)),
        ]),
        if (isSome(totals.toCome))
          Notice(
            l10n.toComeRisk,
            icon: Icons.warning_amber,
            color: AppColors.warning,
            soft: AppColors.warningSoft,
          ),
      ],
    );
  }
}

/// One loan of a lender, with every payment that came back.
class LentLoanScreen extends ConsumerWidget {
  const LentLoanScreen({super.key, required this.pledgeId});
  final String pledgeId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(lentLoanProvider(pledgeId)),
        icon: _icon,
        title: l10n.myEarnings,
        onRetry: () => ref.invalidate(lentLoanProvider(pledgeId)),
        data: (loan) {
          final status = lentText(l10n, loan);
          return SheetPage(
            hero: PageHeading(
              icon: _icon,
              title: status.badge,
              help: status.help,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _Totals(loan.totals),
                FormSection(l10n.loanTitle),
                DetailCard([
                  (l10n.borrowerLabel, loan.firstName),
                  (l10n.purposeLabel, purposeText(l10n, loan.purpose)),
                  (l10n.yearlyRate, formatPercent(loan.ratePct)),
                  (l10n.paidOutOn, bothDates(context, loan.paidOutOn)),
                  if ((loan.nextDate, loan.nextAmount) case (
                    final date?,
                    final amount?,
                  )) ...[
                    (l10n.nextPayment, bothDates(context, date)),
                    (l10n.yourPart, formatMoney(amount)),
                  ],
                  if (loan.closedOn case final date?)
                    (l10n.closedOn, bothDates(context, date)),
                ]),
                FormSection(l10n.receivedPayments),
                if (loan.received.isEmpty)
                  Padding(
                    padding: const EdgeInsets.all(AppSpacing.s4),
                    child: Text(l10n.nothingReceived),
                  )
                else
                  MoneyLines([
                    for (final part in loan.received)
                      (
                        title: bothDates(context, part.paidOn),
                        help: l10n.ofThisInterest(formatMoney(part.interest)),
                        amount: formatMoney(part.amount),
                        badge: part.hasArrived
                            ? null
                            : (
                                colour: AppStatus.pending,
                                label: l10n.instalmentUnderWay,
                              ),
                      ),
                  ]),
              ],
            ),
          );
        },
      ),
    );
  }
}
