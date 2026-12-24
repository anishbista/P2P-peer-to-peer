import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../money/domain/payment.dart';
import '../../requests/domain/requests.dart';
import '../domain/market.dart';

String gradeName(AppLocalizations l10n, String grade) =>
    grade == 'NEW' ? l10n.gradeNoHistory : l10n.gradeName(grade);

/// The points rules of docs/CDE_RULES.md.
String strengthText(AppLocalizations l10n, Strength strength) =>
    switch (strength.code) {
      'R19' => l10n.strengthR19,
      'R20' => l10n.strengthR20,
      'R21' => l10n.strengthR21,
      'R22' => l10n.strengthR22,
      'R23' => l10n.strengthR23,
      'R24' => l10n.strengthR24,
      'R25' => l10n.strengthR25,
      _ => strength.name,
    };

({AppStatus colour, String label}) levelText(
  AppLocalizations l10n,
  Level level,
) => switch (level) {
  Level.strong => (colour: AppStatus.completed, label: l10n.levelStrong),
  Level.fair => (colour: AppStatus.pending, label: l10n.levelFair),
  Level.weak => (colour: AppStatus.failed, label: l10n.levelWeak),
  Level.unknown => (colour: AppStatus.muted, label: l10n.levelUnknown),
};

/// Why a lender cannot pledge more than [Offer.highest].
String limitText(AppLocalizations l10n, Offer offer) =>
    switch (offer.limitedBy?.code) {
      'borrower_cap' => l10n.limitBorrower,
      'lend_request_left' => l10n.limitLendRequest,
      'amount_left' => l10n.limitLeft,
      'small_rest' => l10n.limitRest(formatRoundMoney(offer.lowest)),
      _ => offer.limitedBy?.text ?? '',
    };

({AppStatus colour, String badge, String help}) pledgeText(
  AppLocalizations l10n,
  Pledge pledge,
) => switch (pledge.status) {
  PledgeStatus.active when pledge.listing.stage == BorrowStatus.listed => (
    colour: AppStatus.completed,
    badge: l10n.pledgeActive,
    help: l10n.pledgeActiveHelp,
  ),
  PledgeStatus.active when pledge.listing.stage == BorrowStatus.funding =>
    switch (pledge.payment?.status) {
      PaymentStatus.due => (
        colour: AppStatus.pending,
        badge: l10n.pledgeSend,
        help: l10n.pledgeSendHelp,
      ),
      PaymentStatus.asked || PaymentStatus.done => (
        colour: AppStatus.pending,
        badge: l10n.pledgeSent,
        help: l10n.pledgeSentHelp,
      ),
      _ => (
        colour: AppStatus.pending,
        badge: l10n.pledgeSigned,
        help: l10n.pledgeSignedHelp,
      ),
    },
  PledgeStatus.active => (
    colour: AppStatus.pending,
    badge: l10n.pledgeFull,
    help: l10n.pledgeFullHelp,
  ),
  PledgeStatus.cancelled => (
    colour: AppStatus.muted,
    badge: l10n.pledgeCancelled,
    help: l10n.pledgeCancelledHelp,
  ),
  PledgeStatus.returned => (
    colour: AppStatus.muted,
    badge: l10n.pledgeReturned,
    help: switch (pledge.payment?.status) {
      null || PaymentStatus.dropped => l10n.pledgeReturnedHelp,
      _ => l10n.pledgeBackHelp,
    },
  ),
  PledgeStatus.lent => (
    colour: AppStatus.completed,
    badge: l10n.pledgeLent,
    help: l10n.pledgeLentHelp,
  ),
};
