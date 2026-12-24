import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../figures/presentation/figures_screen.dart';
import '../../registration/presentation/error_text.dart';
import '../../requests/presentation/labels.dart';
import '../../requests/presentation/lend_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/market_repository.dart';
import '../domain/market.dart';
import 'listing_tile.dart';

/// Every loan that looks for lenders, with a filter.
class BrowseScreen extends ConsumerStatefulWidget {
  const BrowseScreen({super.key});

  @override
  ConsumerState<BrowseScreen> createState() => _BrowseScreenState();
}

class _BrowseScreenState extends ConsumerState<BrowseScreen> {
  // Handy steps to choose from, not limits.
  static const _amounts = ['50000', '100000', '200000', '300000'];
  static const _months = [6, 12, 24];

  /// A dropdown cannot show null, so this stands for "all".
  static const _any = '';

  ListingFilter _filter = (lowestGrade: null, most: null, longest: null);

  static String? _orNull(String? value) => value == _any ? null : value;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final value = ref.watch(listingsProvider(_filter));
    return RequestsPage(
      body: SheetPage(
        hero: PageHeading(
          icon: Icons.search,
          title: l10n.findLoans,
          help: l10n.findLoansHelp,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (value.value case Listings(hasLendRequest: false)) ...[
              Notice(l10n.needLendRequest, icon: Icons.info_outline),
              FilledButton(
                onPressed: () async {
                  await openPage(context, const LendScreen());
                  ref.invalidate(listingsProvider);
                },
                child: Text(l10n.makeLendRequest),
              ),
              const SizedBox(height: AppSpacing.s4),
            ],
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                onPressed: () => openPage(context, const FiguresScreen()),
                icon: const Icon(Icons.insights),
                label: Text(l10n.figuresTitle),
              ),
            ),
            Card(
              child: ExpansionTile(
                leading: const Icon(Icons.tune),
                title: Text(l10n.filterTitle),
                shape: const Border(),
                childrenPadding: const EdgeInsets.fromLTRB(
                  AppSpacing.s4,
                  AppSpacing.s2,
                  AppSpacing.s4,
                  0,
                ),
                children: _filters(l10n),
              ),
            ),
            ...value.when(
              data: (listings) => [
                if (listings.results.isEmpty) _Empty(l10n.noLoans),
                for (final listing in listings.results) ListingTile(listing),
              ],
              loading: () => [
                const Padding(
                  padding: EdgeInsets.all(AppSpacing.s6),
                  child: Center(child: CircularProgressIndicator()),
                ),
              ],
              error: (error, _) => [
                Notice.error(errorText(l10n, error)),
                OutlinedButton(
                  onPressed: () => ref.invalidate(listingsProvider),
                  child: Text(l10n.retryButton),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _filters(AppLocalizations l10n) => [
    AppDropdown(
      label: l10n.filterGrade,
      icon: Icons.grade_outlined,
      value: _filter.lowestGrade ?? _any,
      options: {_any: l10n.filterAny, ...gradeOptions(l10n)..remove('NEW')},
      onChanged: (value) => setState(
        () => _filter = (
          lowestGrade: _orNull(value),
          most: _filter.most,
          longest: _filter.longest,
        ),
      ),
    ),
    AppDropdown(
      label: l10n.filterAmount,
      icon: Icons.payments_outlined,
      value: _filter.most ?? _any,
      options: {
        _any: l10n.filterAny,
        for (final amount in _amounts)
          amount: l10n.upToAmount(formatRoundMoney(amount)),
      },
      onChanged: (value) => setState(
        () => _filter = (
          lowestGrade: _filter.lowestGrade,
          most: _orNull(value),
          longest: _filter.longest,
        ),
      ),
    ),
    AppDropdown(
      label: l10n.filterMonths,
      icon: Icons.date_range_outlined,
      value: _filter.longest?.toString() ?? _any,
      options: {
        _any: l10n.filterAny,
        for (final count in _months) '$count': l10n.upToMonths(count),
      },
      onChanged: (value) => setState(
        () => _filter = (
          lowestGrade: _filter.lowestGrade,
          most: _filter.most,
          longest: int.tryParse(value ?? _any),
        ),
      ),
    ),
  ];
}

/// Loans that fit one lend request.
class SuggestionsScreen extends ConsumerWidget {
  const SuggestionsScreen({super.key, required this.lendRequestId});
  final String lendRequestId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final provider = matchesProvider(lendRequestId);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(provider),
        icon: Icons.search,
        title: l10n.suggestedLoans,
        onRetry: () => ref.invalidate(provider),
        data: (listings) => SheetPage(
          hero: PageHeading(
            icon: Icons.search,
            title: l10n.suggestedLoans,
            help: l10n.suggestedLoansHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (listings.isEmpty) _Empty(l10n.noMatches),
              for (final listing in listings) ListingTile(listing),
              OutlinedButton(
                onPressed: () => openPage(context, const BrowseScreen()),
                child: Text(l10n.findLoans),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Empty extends StatelessWidget {
  const _Empty(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(AppSpacing.s6),
    child: Text(text, textAlign: TextAlign.center),
  );
}
