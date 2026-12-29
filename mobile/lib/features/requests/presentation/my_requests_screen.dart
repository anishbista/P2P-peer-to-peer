import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../data/requests_repository.dart';
import '../domain/requests.dart';
import 'labels.dart';
import 'request_screen.dart';
import 'requests_page.dart';

class MyRequestsScreen extends ConsumerWidget {
  const MyRequestsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(myRequestsProvider),
        icon: Icons.list_alt,
        title: l10n.myRequests,
        onRetry: () => ref.invalidate(myRequestsProvider),
        data: (requests) => SheetPage(
          hero: PageHeading(
            icon: Icons.list_alt,
            title: l10n.myRequests,
            help: l10n.myRequestsHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (requests.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noRequests, textAlign: TextAlign.center),
                ),
              for (final request in requests) _RequestTile(request),
            ],
          ),
        ),
      ),
    );
  }
}

class _RequestTile extends StatelessWidget {
  const _RequestTile(this.request);
  final MyRequest request;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final status = statusText(l10n, request);
    final isBorrow = request is BorrowRequest;
    return Card(
      child: InkWell(
        onTap: () => openPage(context, RequestScreen(request: request)),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              IconBadge(isBorrow ? Icons.south_west : Icons.north_east),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      isBorrow ? l10n.borrowRequestName : l10n.lendRequestName,
                      style: text.bodySmall,
                    ),
                    Text(formatMoney(request.amount), style: text.titleMedium),
                    Text(
                      bothDates(context, request.askedOn),
                      style: text.bodySmall,
                    ),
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
