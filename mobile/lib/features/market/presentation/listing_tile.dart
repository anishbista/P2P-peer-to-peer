import 'package:flutter/material.dart';

import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/part_bar.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../requests/presentation/requests_page.dart';
import '../domain/market.dart';
import 'labels.dart';
import 'listing_screen.dart';

/// How much of a loan is still needed.
class NeededBar extends StatelessWidget {
  const NeededBar(this.listing, {super.key});
  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final whole = toPaisa(listing.amount)!;
    return PartBar(
      part: whole - toPaisa(listing.left)!,
      whole: whole,
      label: AppLocalizations.of(
        context,
      ).stillNeeded(formatRoundMoney(listing.left)),
    );
  }
}

/// One loan in a list. A tap opens it.
class ListingTile extends StatelessWidget {
  const ListingTile(this.listing, {super.key});
  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    return Card(
      child: InkWell(
        onTap: () => openPage(context, ListingScreen(id: listing.id)),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${listing.firstName} · ${purposeText(l10n, listing.purpose)}',
                style: text.titleMedium,
              ),
              Text(
                [
                  formatRoundMoney(listing.amount),
                  l10n.monthsCount(listing.termMonths),
                  formatPercent(listing.ratePct),
                ].join(' · '),
                style: text.bodyLarge,
              ),
              const SizedBox(height: AppSpacing.s3),
              NeededBar(listing),
              const SizedBox(height: AppSpacing.s3),
              Wrap(
                spacing: AppSpacing.s2,
                runSpacing: AppSpacing.s2,
                children: [
                  StatusBadge(
                    AppStatus.completed,
                    label: gradeName(l10n, listing.grade),
                  ),
                  if (!listing.fits)
                    StatusBadge(AppStatus.muted, label: l10n.doesNotFit),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
