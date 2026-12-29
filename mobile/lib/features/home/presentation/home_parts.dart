import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/money.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/field_card.dart';
import '../../../core/widgets/form_fields.dart' show FormSection;
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/motion.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/part_bar.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/error_text.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/domain/requests.dart';
import '../../requests/presentation/labels.dart';
import '../../requests/presentation/request_screen.dart';
import '../data/amounts.dart';
import '../domain/home.dart';
import 'home_tab.dart';

/// The main card: one large amount, and what to do about it.
class AmountCard extends ConsumerWidget {
  const AmountCard({
    super.key,
    required this.label,
    required this.amount,
    required this.help,
    required this.first,
    required this.second,
  });

  final String label;

  /// Null: not known yet, then only [help] is shown.
  final String? amount;
  final String help;
  final Widget first;
  final Widget second;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final soft = Colors.white.withValues(alpha: 0.8);
    final large = text.displaySmall?.copyWith(color: Colors.white);
    final isHidden = ref.watch(amountsHiddenProvider);
    return FieldCard(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.s4,
        AppSpacing.s3,
        AppSpacing.s4,
        AppSpacing.s4,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              // As wide as the eye, so the label stays in the middle.
              const SizedBox(width: 48),
              Flexible(
                child: Text(
                  label,
                  style: text.bodyLarge?.copyWith(color: soft),
                ),
              ),
              IconButton(
                tooltip: isHidden ? l10n.showAmounts : l10n.hideAmounts,
                onPressed: ref.read(amountsHiddenProvider.notifier).toggle,
                color: soft,
                icon: Icon(
                  isHidden
                      ? Icons.visibility_off_outlined
                      : Icons.visibility_outlined,
                ),
              ),
            ],
          ),
          if (amount case final amount?)
            FittedBox(
              fit: BoxFit.scaleDown,
              child: isHidden
                  ? Text(hiddenAmount, style: large)
                  : CountUp(amount, style: large),
            ),
          Text(
            help,
            textAlign: TextAlign.center,
            style: text.bodyLarge?.copyWith(color: soft),
          ),
          const SizedBox(height: AppSpacing.s4),
          SideBySide(first, second),
        ],
      ),
    );
  }
}

/// The main card for someone without a running loan.
class StartCard extends StatelessWidget {
  const StartCard({
    super.key,
    required this.icon,
    required this.title,
    required this.help,
    required this.button,
    required this.onTap,
    this.second,
  });

  final IconData icon;
  final String title;
  final String help;
  final String button;
  final VoidCallback onTap;
  final Widget? second;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return FieldCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Center(child: IconBadge(icon, large: true, onField: true)),
          const SizedBox(height: AppSpacing.s4),
          Text(
            title,
            textAlign: TextAlign.center,
            style: text.headlineSmall?.copyWith(color: Colors.white),
          ),
          const SizedBox(height: AppSpacing.s1),
          Text(
            help,
            textAlign: TextAlign.center,
            style: text.bodyLarge?.copyWith(
              color: Colors.white.withValues(alpha: 0.8),
            ),
          ),
          const SizedBox(height: AppSpacing.s5),
          FilledButton(
            style: FieldCard.mainButton(context),
            onPressed: onTap,
            child: Text(button, textAlign: TextAlign.center),
          ),
          if (second case final second?) ...[
            const SizedBox(height: AppSpacing.s3),
            second,
          ],
        ],
      ),
    );
  }
}

/// Holds the place of the main card while its numbers are read.
class LoadingCard extends StatelessWidget {
  const LoadingCard({super.key});

  @override
  Widget build(BuildContext context) => FieldCard(
    child: SizedBox(
      height: 176,
      child: Center(
        child: CircularProgressIndicator(color: context.look.copper),
      ),
    ),
  );
}

/// The main numbers could not be read. The rest of the page still works.
class FailedCard extends StatelessWidget {
  const FailedCard({super.key, required this.error, required this.onRetry});
  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Notice.error(errorText(l10n, error)),
        OutlinedButton(onPressed: onRetry, child: Text(l10n.retryButton)),
      ],
    );
  }
}

/// A small card with one fact: what it is, the value, and a caption.
class FactCard extends StatelessWidget {
  const FactCard({
    super.key,
    required this.icon,
    required this.label,
    required this.value,
    required this.onTap,
    this.caption,
    this.captionColor,
    this.isMain = false,
  });

  final IconData icon;
  final String label;
  final String value;
  final String? caption;
  final Color? captionColor;
  final VoidCallback onTap;

  /// Stands out from the others.
  final bool isMain;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return TapCard(
      onTap: onTap,
      color: isMain ? context.look.primarySoft : AppColors.surface,
      border: isMain ? context.look.primarySoft : context.look.border,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: isMain
            ? MainAxisAlignment.spaceBetween
            : MainAxisAlignment.center,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(icon, size: 20, color: context.look.link),
                  const SizedBox(width: AppSpacing.s2),
                  Expanded(child: Text(label, style: text.bodySmall)),
                ],
              ),
              const SizedBox(height: AppSpacing.s1),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: Text(
                  value,
                  style: text.titleMedium?.copyWith(fontSize: isMain ? 24 : 20),
                ),
              ),
              if (caption case final caption?)
                Text(
                  caption,
                  style: text.bodySmall?.copyWith(color: captionColor),
                ),
            ],
          ),
          if (isMain)
            Align(
              alignment: Alignment.centerRight,
              child: CircleAvatar(
                backgroundColor: context.look.primary,
                foregroundColor: Colors.white,
                child: Icon(Icons.arrow_forward),
              ),
            ),
        ],
      ),
    );
  }
}

/// A title, and a link to the whole list on the right.
class ListHeading extends StatelessWidget {
  const ListHeading(this.title, {super.key, required this.onSeeAll});
  final String title;
  final VoidCallback onSeeAll;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(child: FormSection(title)),
      Flexible(
        child: Align(
          alignment: Alignment.centerRight,
          child: TextButton(
            onPressed: onSeeAll,
            child: Text(
              AppLocalizations.of(context).seeAll,
              textAlign: TextAlign.end,
            ),
          ),
        ),
      ),
    ],
  );
}

/// The request that is under way, with its status.
class OpenRequestCard extends ConsumerWidget {
  const OpenRequestCard({
    super.key,
    required this.isLending,
    required this.onOpen,
  });
  final bool isLending;
  final OpenPage onOpen;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // If it cannot be read, "Requests" shows why.
    final all = ref.watch(myRequestsProvider).value ?? const <MyRequest>[];
    final request = openRequest(all, lending: isLending);
    if (request == null) return const SizedBox.shrink();
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final money = ref.watch(homeMoneyProvider);
    final status = statusText(l10n, request);
    final name = isLending ? l10n.lendRequestName : l10n.borrowRequestName;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s3),
      child: TapCard(
        color: status.colour.soft,
        border: status.colour.soft,
        onTap: () => onOpen(RequestScreen(request: request)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(Icons.hourglass_top, color: status.colour.color),
                const SizedBox(width: AppSpacing.s3),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        status.title,
                        style: text.titleMedium?.copyWith(
                          color: status.colour.color,
                        ),
                      ),
                      Text(
                        '$name · ${money(request.amount)}',
                        style: text.bodySmall,
                      ),
                    ],
                  ),
                ),
                Icon(Icons.chevron_right, color: status.colour.color),
              ],
            ),
            if (request case BorrowRequest(
              status: BorrowStatus.listed,
              :final pledged?,
            )) ...[
              const SizedBox(height: AppSpacing.s3),
              PartBar(
                part: toPaisa(pledged) ?? BigInt.zero,
                whole: toPaisa(request.amount) ?? BigInt.zero,
                label: l10n.pledgedPart(money(pledged), money(request.amount)),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
