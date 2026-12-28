import '../../../core/theme/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../money/domain/payment.dart';
import '../domain/requests.dart';

/// How a status is shown: short on the badge, longer on the request's page.
typedef StatusText = ({
  AppStatus colour,
  String badge,
  String title,
  String help,
});

StatusText statusText(AppLocalizations l10n, MyRequest request) =>
    switch (request) {
      BorrowRequest(
        status: BorrowStatus.funding,
        feePayment: Payment(status: PaymentStatus.due),
      ) =>
        _status(AppStatus.pending, l10n.statusFunding, l10n.statusFeeHelp),
      BorrowRequest(:final status) => _borrowStatus(l10n, status),
      LendRequest(:final status) => _lendStatus(l10n, status),
    };

StatusText _status(
  AppStatus colour,
  String badge,
  String help, {
  String? title,
}) => (colour: colour, badge: badge, title: title ?? badge, help: help);

StatusText _inReview(AppLocalizations l10n) => _status(
  AppStatus.pending,
  l10n.statusInReview,
  l10n.statusInReviewHelp,
  title: l10n.statusInReviewTitle,
);

StatusText _borrowStatus(AppLocalizations l10n, BorrowStatus status) =>
    switch (status) {
      BorrowStatus.submitted => _status(
        AppStatus.muted,
        l10n.statusUnfinished,
        l10n.statusUnfinishedHelp,
      ),
      BorrowStatus.inReview => _inReview(l10n),
      BorrowStatus.needsInfo => _status(
        AppStatus.pending,
        l10n.statusNeedsInfo,
        l10n.statusNeedsInfoHelp,
      ),
      BorrowStatus.listed => _status(
        AppStatus.completed,
        l10n.statusListed,
        l10n.statusListedHelp,
      ),
      BorrowStatus.signing => _status(
        AppStatus.pending,
        l10n.statusSigning,
        l10n.statusSigningHelp,
      ),
      BorrowStatus.funding => _status(
        AppStatus.pending,
        l10n.statusFunding,
        l10n.statusFundingHelp,
      ),
      BorrowStatus.paidOut => _status(
        AppStatus.completed,
        l10n.statusPaidOut,
        l10n.statusPaidOutHelp,
      ),
      BorrowStatus.declined => _status(
        AppStatus.failed,
        l10n.statusDeclined,
        l10n.statusDeclinedHelp,
      ),
      BorrowStatus.cancelled => _status(
        AppStatus.muted,
        l10n.statusCancelled,
        l10n.statusCancelledHelp,
      ),
      BorrowStatus.expired => _status(
        AppStatus.muted,
        l10n.statusExpired,
        l10n.statusExpiredHelp,
      ),
      BorrowStatus.refunded => _status(
        AppStatus.failed,
        l10n.statusRefunded,
        l10n.statusRefundedHelp,
      ),
    };

StatusText _lendStatus(AppLocalizations l10n, LendStatus status) =>
    switch (status) {
      LendStatus.submitted => _borrowStatus(l10n, BorrowStatus.submitted),
      LendStatus.inReview => _inReview(l10n),
      LendStatus.needsInfo => _borrowStatus(l10n, BorrowStatus.needsInfo),
      LendStatus.open => _status(
        AppStatus.completed,
        l10n.statusOpen,
        l10n.statusOpenHelp,
      ),
      LendStatus.usedUp => _status(
        AppStatus.completed,
        l10n.statusUsedUp,
        l10n.statusUsedUpHelp,
      ),
      LendStatus.declined => _borrowStatus(l10n, BorrowStatus.declined),
      LendStatus.cancelled => _borrowStatus(l10n, BorrowStatus.cancelled),
      LendStatus.expired => _borrowStatus(l10n, BorrowStatus.expired),
    };

Map<String, String> gradeOptions(AppLocalizations l10n) => {
  'A': l10n.gradeA,
  'B': l10n.gradeB,
  'C': l10n.gradeC,
  'NEW': l10n.gradeNew,
};

/// The reasons a borrower can choose from. The server saves the English text.
Map<String, String> purposeOptions(AppLocalizations l10n) => {
  'Home repair': l10n.purposeHome,
  'Shop stock': l10n.purposeShop,
  'Business': l10n.purposeBusiness,
  'Education': l10n.purposeEducation,
  'Medical treatment': l10n.purposeMedical,
  'Farming': l10n.purposeFarming,
  'Vehicle': l10n.purposeVehicle,
  'Household goods': l10n.purposeHousehold,
  'Family event': l10n.purposeFamily,
  'Other': l10n.purposeOther,
};

/// Older requests have a reason that the borrower typed. It is shown as it is.
String purposeText(AppLocalizations l10n, String purpose) =>
    purposeOptions(l10n)[purpose] ?? purpose;

/// Lengths to choose from, within the limits an Admin has set.
Map<String, String> monthOptions(AppLocalizations l10n, int min, int max) {
  final months = [3, 6, 12, 24, 36].where((m) => m >= min && m <= max);
  return {
    for (final count in months.isEmpty ? [max] : months)
      '$count': l10n.monthsCount(count),
  };
}

/// The rules (R...) are in docs/CDE_RULES.md, the lend checks (L...) in docs/LOS.md.
String reasonText(AppLocalizations l10n, Reason reason) {
  if (reason.unknown) return l10n.reasonUnknown;
  return switch ((reason.code, reason.limits)) {
    ('R01', _) => l10n.reasonR01,
    ('R02', [final min, final max]) => l10n.reasonR02(min, max),
    ('R03', _) => l10n.reasonR03,
    ('R04', _) => l10n.reasonR04,
    ('R05', [final days]) => l10n.reasonR05(days),
    ('R06', _) => l10n.reasonR06,
    ('R07', [final min, final max]) => l10n.reasonR07(min, max),
    ('R08', _) => l10n.reasonR08,
    ('R09', [final percent]) => l10n.reasonR09(percent),
    ('R10', _) => l10n.reasonR10,
    ('R11', _) => l10n.reasonR11,
    ('R12', _) => l10n.reasonR12,
    ('R13', [final percent]) => l10n.reasonR13(percent),
    ('R14', _) => l10n.reasonR14,
    ('R15', [final count]) => l10n.reasonR15(count),
    ('R16', _) => l10n.reasonR16,
    ('R17' || 'L4', _) => l10n.reasonBankName,
    ('R18' || 'L5', _) => l10n.reasonPhone,
    ('POINTS', _) => l10n.reasonPoints,
    ('NO_SCORE', _) => l10n.reasonNoScore,
    ('AMOUNT', [final amount]) => l10n.reasonAmount(amount),
    ('ALWAYS', _) => l10n.reasonAlways,
    ('L1', _) => l10n.reasonL1,
    ('L2', [final amount]) => l10n.reasonL2(amount),
    ('L3', [final amount]) => l10n.reasonL3(amount),
    _ => reason.text,
  };
}
