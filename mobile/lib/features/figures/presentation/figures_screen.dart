import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/figures_repository.dart';
import '../domain/figures.dart';

const _icon = Icons.insights;

/// "How our loans are doing": late loans and losses, for everyone to see.
class FiguresScreen extends ConsumerWidget {
  const FiguresScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(figuresProvider),
        icon: _icon,
        title: l10n.figuresTitle,
        onRetry: () => ref.invalidate(figuresProvider),
        data: (all) => SheetPage(
          hero: PageHeading(
            icon: _icon,
            title: l10n.figuresTitle,
            help: l10n.figuresAsOf(bothDates(context, all.now.asOf)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: _parts(context, l10n, all),
          ),
        ),
      ),
    );
  }

  List<Widget> _parts(
    BuildContext context,
    AppLocalizations l10n,
    PlatformFigures all,
  ) {
    final now = all.now;
    return [
      Notice(
        l10n.figuresRisk,
        icon: Icons.warning_amber,
        color: AppColors.warning,
        soft: AppColors.warningSoft,
      ),
      if (now.loans == 0)
        Padding(
          padding: const EdgeInsets.all(AppSpacing.s6),
          child: Text(l10n.figuresNoLoans, textAlign: TextAlign.center),
        )
      else ...[
        FormSection(l10n.figuresLate),
        DetailCard([
          (l10n.figuresRunning, '${now.running}'),
          (l10n.figuresStillOut, formatMoney(now.stillOut)),
          (l10n.figuresLateLoans, '${now.lateLoans}'),
          (l10n.figuresLateMoney, _part(now.lateOut, now.latePct)),
          (l10n.figuresVeryLate(all.defaultAfterDays), '${now.defaultedLoans}'),
        ]),
        FormSection(l10n.figuresLosses),
        DetailCard([
          (l10n.figuresLent, formatMoney(now.lent)),
          (l10n.figuresWrittenOff, '${now.writtenOffLoans}'),
          (l10n.figuresLost, _part(now.lost, now.lostPct)),
        ]),
        Padding(
          padding: const EdgeInsets.only(bottom: AppSpacing.s4),
          child: Text(l10n.figuresHelp),
        ),
      ],
      if (all.months.isNotEmpty) ...[
        FormSection(l10n.figuresMonths),
        Card(
          child: Column(
            children: [
              for (final (index, month) in all.months.indexed) ...[
                if (index > 0) const Divider(),
                ListTile(
                  title: Text(bothDates(context, month.asOf)),
                  subtitle: Text(
                    '${l10n.figuresMonthLate(_part(month.lateOut, month.latePct))}\n'
                    '${l10n.figuresMonthLost(_part(month.lost, month.lostPct))}',
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    ];
  }

  static String _part(String amount, String? pct) =>
      pct == null ? formatMoney(amount) : '${formatMoney(amount)} ($pct%)';
}
