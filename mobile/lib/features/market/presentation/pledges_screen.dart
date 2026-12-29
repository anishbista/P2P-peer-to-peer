import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../agreements/presentation/agreement_screen.dart';
import '../../loans/presentation/portfolio_screen.dart';
import '../../money/presentation/payment_card.dart';
import '../../registration/presentation/error_text.dart';
import '../../requests/domain/requests.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/market_repository.dart';
import '../domain/market.dart';
import 'labels.dart';
import 'listing_tile.dart';

class PledgesScreen extends ConsumerWidget {
  const PledgesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(pledgesProvider),
        icon: Icons.handshake_outlined,
        title: l10n.myPledges,
        onRetry: () => ref.invalidate(pledgesProvider),
        data: (pledges) => SheetPage(
          hero: PageHeading(
            icon: Icons.handshake_outlined,
            title: l10n.myPledges,
            help: l10n.myPledgesHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (pledges.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noPledges, textAlign: TextAlign.center),
                ),
              for (final pledge in pledges) _PledgeTile(pledge),
            ],
          ),
        ),
      ),
    );
  }
}

class _PledgeTile extends StatelessWidget {
  const _PledgeTile(this.pledge);
  final Pledge pledge;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final status = pledgeText(l10n, pledge);
    final listing = pledge.listing;
    return Card(
      child: InkWell(
        onTap: () => openPage(context, PledgeScreen(pledge: pledge)),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              const IconBadge(Icons.handshake_outlined),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${listing.firstName} · ${purposeText(l10n, listing.purpose)}',
                      style: text.bodySmall,
                    ),
                    Text(formatMoney(pledge.amount), style: text.titleMedium),
                    const SizedBox(height: AppSpacing.s2),
                    StatusBadge(status.colour, label: status.badge),
                  ],
                ),
              ),
              Icon(Icons.chevron_right, color: context.look.muted),
            ],
          ),
        ),
      ),
    );
  }
}

/// One pledge: where the loan is, and a way back while it is not full.
class PledgeScreen extends ConsumerStatefulWidget {
  const PledgeScreen({super.key, required this.pledge});
  final Pledge pledge;

  @override
  ConsumerState<PledgeScreen> createState() => _PledgeScreenState();
}

class _PledgeScreenState extends ConsumerState<PledgeScreen> {
  late Pledge _pledge = widget.pledge;
  bool _busy = false;
  Object? _error;

  Future<void> _cancel() async {
    final l10n = AppLocalizations.of(context);
    final sure = await confirm(
      context,
      title: l10n.cancelPledgeTitle,
      body: l10n.cancelPledgeBody,
      no: l10n.keepRequest,
      yes: l10n.cancelPledge,
    );
    if (sure && mounted) await _run((all) => all.cancel(_pledge.id));
  }

  Future<void> _refresh() => _run((all) => all.pledgeById(_pledge.id));

  Future<void> _run(Future<Pledge> Function(MarketRepository) call) =>
      _show(() => ref.read(marketActionsProvider).send(call));

  Future<void> _show(Future<Pledge> Function() call) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final pledge = await call();
      if (mounted) setState(() => _pledge = pledge);
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final status = pledgeText(l10n, _pledge);
    final listing = _pledge.listing;
    return RequestsPage(
      body: SheetPage(
        hero: PageHeading(
          icon: Icons.handshake_outlined,
          title: status.badge,
          help: status.help,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (listing.stage == BorrowStatus.listed)
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s4),
                child: NeededBar(listing),
              ),
            if (_pledge.agreement case final id?)
              AgreementButton(id: id, stage: listing.stage, onReturn: _refresh),
            if (_pledge.status == PledgeStatus.lent)
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s4),
                child: FilledButton(
                  onPressed: () =>
                      openPage(context, LentLoanScreen(pledgeId: _pledge.id)),
                  child: Text(l10n.seeEarnings),
                ),
              ),
            // Once it is lent, the loan itself says it.
            if (_pledge.payment case final payment?
                when _pledge.status != PledgeStatus.lent)
              PaymentCard(
                payment: payment,
                isFee: false,
                busy: _busy,
                onPay: () => _show(
                  () => ref.read(marketActionsProvider).sendShare(_pledge.id),
                ),
                onLookAgain: _refresh,
              ),
            DetailCard([
              (l10n.pledgeAmount, formatMoney(_pledge.amount)),
              (l10n.pledgedOn, bothDates(context, _pledge.pledgedOn)),
              (l10n.borrowerLabel, listing.firstName),
              (l10n.purposeLabel, purposeText(l10n, listing.purpose)),
              (l10n.loanAmount, formatMoney(listing.amount)),
              (l10n.loanLength, l10n.monthsCount(listing.termMonths)),
              (l10n.yearlyRate, formatPercent(listing.ratePct)),
              (l10n.gradeLabel, gradeName(l10n, listing.grade)),
              if (listing.stage == BorrowStatus.listed)
                (l10n.openUntil, bothDates(context, listing.openUntil)),
            ]),
            if (_pledge.status == PledgeStatus.active)
              Notice(
                l10n.pledgeRisk,
                icon: Icons.warning_amber,
                color: AppColors.warning,
                soft: AppColors.warningSoft,
              ),
            if (_error case final error?) Notice.error(errorText(l10n, error)),
            if (_pledge.canCancel)
              TextButton(
                onPressed: _busy ? null : _cancel,
                style: TextButton.styleFrom(foregroundColor: AppColors.danger),
                child: Text(l10n.cancelPledge),
              ),
          ],
        ),
      ),
    );
  }
}
