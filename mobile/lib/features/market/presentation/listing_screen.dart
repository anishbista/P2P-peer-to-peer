import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../registration/presentation/error_text.dart';
import '../../registration/presentation/step_form.dart';
import '../../requests/presentation/lend_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/market_repository.dart';
import '../domain/market.dart';
import 'labels.dart';
import 'listing_tile.dart';
import 'pledges_screen.dart';

/// One loan: what it is, why its grade, the risk, and the pledge.
class ListingScreen extends ConsumerStatefulWidget {
  const ListingScreen({super.key, required this.id});
  final String id;

  @override
  ConsumerState<ListingScreen> createState() => _ListingScreenState();
}

class _ListingScreenState extends ConsumerState<ListingScreen> {
  final _amount = TextEditingController();
  bool _accepts = false;

  /// Set when someone else took the last part, or the loan closed.
  Object? _gone;

  @override
  void dispose() {
    _amount.dispose();
    super.dispose();
  }

  Future<bool> _askFirst() {
    final l10n = AppLocalizations.of(context);
    return confirm(
      context,
      title: l10n.pledgeConfirmTitle(formatRoundMoney(_amount.text.trim())),
      body: '${l10n.pledgeRisk}\n\n${l10n.pledgeNoMoney}',
      no: l10n.keepLooking,
      yes: l10n.pledgeButton,
    );
  }

  Future<void> _pledge(Listing listing) async {
    final amount = _amount.text.trim();
    try {
      final pledge = await ref
          .read(marketActionsProvider)
          .send((repository) => repository.pledge(listing.id, amount));
      if (mounted) await replacePage(context, PledgeScreen(pledge: pledge));
    } on ApiException catch (error) {
      if (mounted && {'listing_full', 'listing_closed'}.contains(error.code)) {
        setState(() => _gone = error);
      }
      rethrow;
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    if (_gone case final error?) {
      return RequestsPage(
        body: SheetPage(
          hero: PageHeading(icon: Icons.search, title: l10n.pledgeTitle),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Notice(errorText(l10n, error), icon: Icons.info_outline),
              FilledButton(
                onPressed: () => Navigator.of(context).maybePop(),
                child: Text(l10n.keepLooking),
              ),
            ],
          ),
        ),
      );
    }
    final provider = listingProvider(widget.id);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(provider),
        icon: Icons.search,
        title: l10n.findLoans,
        onRetry: () => ref.invalidate(provider),
        data: (detail) => detail.offer.problem == null
            ? _form(l10n, detail)
            : _closed(l10n, detail, detail.offer.problem!),
      ),
    );
  }

  Widget _form(AppLocalizations l10n, ListingDetail detail) {
    final offer = detail.offer;
    final min = toPaisa(offer.lowest)!, max = toPaisa(offer.highest)!;
    final left = toPaisa(detail.listing.left)!;
    final range = l10n.amountRange(
      formatRoundMoney(offer.lowest),
      formatRoundMoney(offer.highest),
    );
    return StepForm(
      icon: Icons.person_outline,
      title: l10n.loanFor(detail.listing.firstName),
      help: purposeText(l10n, detail.listing.purpose),
      submitLabel: l10n.pledgeButton,
      askFirst: _askFirst,
      onSubmit: _accepts ? () => _pledge(detail.listing) : null,
      children: [
        ..._about(l10n, detail),
        FormSection(l10n.pledgeTitle),
        Notice(
          l10n.pledgeRisk,
          icon: Icons.warning_amber,
          color: AppColors.danger,
          soft: AppColors.dangerSoft,
        ),
        Notice(l10n.pledgeNoMoney, icon: Icons.info_outline),
        AppTextField(
          controller: _amount,
          label: l10n.amountLabel,
          helper: '$range. ${limitText(l10n, offer)}',
          icon: Icons.payments_outlined,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          validator: (l10n, value) {
            final amount = toPaisa(value);
            if (amount == null) return l10n.fieldInvalid;
            if (amount < min) return range;
            if (amount > max) return '$range. ${limitText(l10n, offer)}';
            final rest = left - amount;
            return rest > BigInt.zero && rest < min
                ? l10n.limitRest(formatRoundMoney(offer.lowest))
                : null;
          },
        ),
        CheckboxListTile(
          value: _accepts,
          onChanged: (value) => setState(() => _accepts = value!),
          title: Text(l10n.pledgeAccept),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
      ],
    );
  }

  /// The loan can be looked at, but this lender cannot pledge.
  Widget _closed(
    AppLocalizations l10n,
    ListingDetail detail,
    Problem problem,
  ) => SheetPage(
    hero: PageHeading(
      icon: Icons.person_outline,
      title: l10n.loanFor(detail.listing.firstName),
      help: purposeText(l10n, detail.listing.purpose),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ..._about(l10n, detail),
        Notice(
          codeText(l10n, problem.code) ?? problem.text,
          icon: Icons.info_outline,
        ),
        if (problem.code == 'already_pledged')
          FilledButton(
            onPressed: () => replacePage(context, const PledgesScreen()),
            child: Text(l10n.myPledges),
          )
        else if ({'lend_request_needed', 'does_not_fit'}.contains(problem.code))
          FilledButton(
            onPressed: () async {
              await openPage(context, const LendScreen());
              ref.invalidate(listingProvider(widget.id));
            },
            child: Text(l10n.makeLendRequest),
          ),
      ],
    ),
  );

  List<Widget> _about(AppLocalizations l10n, ListingDetail detail) {
    final listing = detail.listing;
    final text = Theme.of(context).textTheme;
    return [
      Padding(
        padding: const EdgeInsets.only(bottom: AppSpacing.s4),
        child: NeededBar(listing),
      ),
      DetailCard([
        (l10n.loanAmount, formatMoney(listing.amount)),
        (l10n.loanLength, l10n.monthsCount(listing.termMonths)),
        (l10n.yearlyRate, formatPercent(listing.ratePct)),
        (l10n.monthlyPayment, formatMoney(detail.monthlyAmount)),
        (l10n.totalInterest, formatMoney(detail.totalInterest)),
        (l10n.gradeLabel, gradeName(l10n, listing.grade)),
        (l10n.openUntil, bothDates(context, listing.openUntil)),
      ]),
      FormSection(l10n.whyGrade),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (final part in detail.strengths)
                Padding(
                  padding: const EdgeInsets.only(bottom: AppSpacing.s3),
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          strengthText(l10n, part),
                          style: text.bodyLarge,
                        ),
                      ),
                      const SizedBox(width: AppSpacing.s3),
                      StatusBadge(
                        levelText(l10n, part.level).colour,
                        label: levelText(l10n, part.level).label,
                      ),
                    ],
                  ),
                ),
              Text(l10n.whyGradeHelp, style: text.bodySmall),
            ],
          ),
        ),
      ),
    ];
  }
}
