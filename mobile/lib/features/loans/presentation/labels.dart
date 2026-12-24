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
  LoanStatus.late => (
    colour: AppStatus.pending,
    badge: l10n.loanLate,
    help: l10n.loanLateHelp,
  ),
  // Not red, and without hard words: reminders stay polite.
  LoanStatus.defaulted => (
    colour: AppStatus.pending,
    badge: l10n.loanDefaulted,
    help: l10n.loanDefaultedHelp,
  ),
  LoanStatus.writtenOff => (
    colour: AppStatus.pending,
    badge: l10n.loanWrittenOff,
    help: isSome(loan.left)
        ? l10n.loanWrittenOffHelp
        : l10n.loanWrittenOffPaidHelp,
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
  LoanStatus.late => (
    colour: AppStatus.pending,
    badge: l10n.loanLate,
    help: l10n.lentLateHelp,
  ),
  LoanStatus.defaulted => (
    colour: AppStatus.failed,
    badge: l10n.lentDefaulted,
    help: l10n.lentDefaultedHelp,
  ),
  LoanStatus.writtenOff => (
    colour: AppStatus.failed,
    badge: l10n.loanWrittenOff,
    help: l10n.lentWrittenOffHelp,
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
