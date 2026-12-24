import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../domain/loans.dart';

/// Whether an amount from the server is more than nothing.
bool isSome(String amount) => (toPaisa(amount) ?? BigInt.zero) > BigInt.zero;

({AppStatus colour, String badge, String help}) loanText(
  AppLocalizations l10n,
  MyLoan loan,
) => switch (loan.status) {
  LoanStatus.closed => (
    colour: AppStatus.completed,
    badge: l10n.loanClosed,
    help: l10n.loanClosedHelp,
  ),
  LoanStatus.active when loan.next?.isLate ?? false => (
    colour: AppStatus.pending,
    badge: l10n.loanLate,
    help: l10n.loanLateHelp,
  ),
  LoanStatus.active => (
    colour: AppStatus.completed,
    badge: l10n.loanActive,
    help: l10n.loanActiveHelp,
  ),
};

({AppStatus colour, String badge, String help}) lentText(
  AppLocalizations l10n,
  LentLoan loan,
) => switch (loan.status) {
  LoanStatus.closed => (
    colour: AppStatus.completed,
    badge: l10n.loanClosed,
    help: l10n.lentClosedHelp,
  ),
  LoanStatus.active when isSome(loan.totals.late) => (
    colour: AppStatus.pending,
    badge: l10n.loanLate,
    help: l10n.lentLateHelp,
  ),
  LoanStatus.active => (
    colour: AppStatus.completed,
    badge: l10n.loanActive,
    help: l10n.lentActiveHelp,
  ),
};

({AppStatus colour, String label}) instalmentText(
  AppLocalizations l10n,
  InstalmentState state,
) => switch (state) {
  InstalmentState.paid => (
    colour: AppStatus.completed,
    label: l10n.instalmentPaid,
  ),
  InstalmentState.underWay => (
    colour: AppStatus.pending,
    label: l10n.instalmentUnderWay,
  ),
  InstalmentState.late => (
    colour: AppStatus.pending,
    label: l10n.instalmentLate,
  ),
  InstalmentState.open => (colour: AppStatus.muted, label: l10n.instalmentOpen),
  InstalmentState.notNeeded => (
    colour: AppStatus.muted,
    label: l10n.instalmentNotNeeded,
  ),
};
