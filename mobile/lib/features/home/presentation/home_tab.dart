import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/platform/platform_settings.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/motion.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../complaints/presentation/complaints_screen.dart';
import '../../loans/data/loans_repository.dart';
import '../../messages/data/messages_repository.dart';
import '../../messages/presentation/messages_screen.dart';
import '../../registration/domain/registration.dart';
import '../data/amounts.dart';
import 'borrow_home.dart';
import 'lend_home.dart';

/// Opens a page. Everything on the home screen is read again afterwards.
typedef OpenPage = Future<void> Function(Widget page);

/// The home screen: greeting, then what matters now to a borrower or lender.
class HomeTabPage extends ConsumerWidget {
  const HomeTabPage({
    super.key,
    required this.registration,
    required this.isLending,
    required this.onLending,
    required this.onOpen,
    required this.onSeeLoans,
    required this.onSeeProfile,
    required this.onRefresh,
  });

  final Registration registration;
  final bool isLending;
  final ValueChanged<bool> onLending;
  final OpenPage onOpen;
  final VoidCallback onSeeLoans;
  final VoidCallback onSeeProfile;
  final VoidCallback onRefresh;

  Future<void> _refresh(WidgetRef ref) async {
    onRefresh();
    try {
      // The main numbers. The rest may come a moment later.
      if (isLending && registration.canLend) {
        await ref.read(portfolioProvider.future);
      } else if (registration.canBorrow) {
        await ref.read(loansProvider.future);
      }
    } catch (_) {
      // The page shows what went wrong, with a button to try again.
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final canBoth = registration.canBorrow && registration.canLend;
    return RefreshIndicator(
      onRefresh: () => _refresh(ref),
      color: context.look.primary,
      backgroundColor: AppColors.surface,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: EdgeInsets.fromLTRB(
          AppSpacing.s4,
          AppSpacing.s3,
          AppSpacing.s4,
          AppSpacing.s4 + MediaQuery.paddingOf(context).bottom,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _Header(
              firstName: registration.personal!.firstName,
              onOpen: onOpen,
              onSeeProfile: onSeeProfile,
            ),
            const SizedBox(height: AppSpacing.s4),
            if (canBoth) ...[
              _ModeSwitch(isLending: isLending, onLending: onLending),
              const SizedBox(height: AppSpacing.s4),
            ],
            if (isLending && registration.canLend)
              LendHome(
                key: const ValueKey('lend'),
                onOpen: onOpen,
                onSeeLoans: onSeeLoans,
              )
            else if (registration.canBorrow)
              BorrowHome(
                key: const ValueKey('borrow'),
                onOpen: onOpen,
                onSeeLoans: onSeeLoans,
              )
            else
              Notice(l10n.errorRole, icon: Icons.info_outline),
          ],
        ),
      ),
    );
  }
}

class _Header extends ConsumerWidget {
  const _Header({
    required this.firstName,
    required this.onOpen,
    required this.onSeeProfile,
  });

  final String firstName;
  final OpenPage onOpen;
  final VoidCallback onSeeProfile;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final today = ref.watch(platformSettingsProvider).value?.today;
    final unread = ref.watch(unreadProvider).value ?? 0;
    return Row(
      children: [
        Tooltip(
          message: l10n.navProfile,
          child: Ink(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [context.look.primary, context.look.night],
              ),
            ),
            child: InkWell(
              customBorder: const CircleBorder(),
              onTap: onSeeProfile,
              child: Center(
                child: Text(
                  firstName.characters.first.toUpperCase(),
                  textScaler: TextScaler.noScaling,
                  style: text.titleMedium?.copyWith(
                    fontSize: 20,
                    color: context.look.copper,
                  ),
                ),
              ),
            ),
          ),
        ),
        const SizedBox(width: AppSpacing.s3),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (today != null)
                Text(dayLine(context, today), style: text.bodySmall),
              Text(switch (ref.watch(hourProvider)) {
                < 12 => l10n.greetMorning(firstName),
                < 17 => l10n.greetAfternoon(firstName),
                _ => l10n.greetEvening(firstName),
              }, style: text.titleMedium?.copyWith(fontSize: 18)),
            ],
          ),
        ),
        const SizedBox(width: AppSpacing.s2),
        _button(
          context,
          Icons.support_agent,
          l10n.complaintsTitle,
          () => onOpen(const ComplaintsScreen()),
        ),
        const SizedBox(width: AppSpacing.s2),
        Badge(
          isLabelVisible: unread > 0,
          backgroundColor: AppColors.warning,
          label: Text('$unread'),
          child: _button(
            context,
            Icons.notifications_outlined,
            unread == 0
                ? l10n.messagesTitle
                : '${l10n.messagesTitle}: ${l10n.newMessages(unread)}',
            () => onOpen(const MessagesScreen()),
          ),
        ),
      ],
    );
  }

  Widget _button(
    BuildContext context,
    IconData icon,
    String label,
    VoidCallback onTap,
  ) => IconButton(
    tooltip: label,
    onPressed: onTap,
    icon: Icon(icon),
    style: IconButton.styleFrom(
      fixedSize: const Size.square(48),
      foregroundColor: context.look.link,
      backgroundColor: AppColors.surface,
      side: BorderSide(color: context.look.border),
    ),
  );
}

/// Borrowing or lending, with a pill that slides to the chosen side.
class _ModeSwitch extends StatelessWidget {
  const _ModeSwitch({required this.isLending, required this.onLending});
  final bool isLending;
  final ValueChanged<bool> onLending;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RiseIn(
      child: Container(
        padding: const EdgeInsets.all(AppSpacing.s1),
        decoration: BoxDecoration(
          color: context.look.mutedSoft,
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        child: Stack(
          children: [
            Positioned.fill(
              child: AnimatedAlign(
                duration: MediaQuery.disableAnimationsOf(context)
                    ? Duration.zero
                    : const Duration(milliseconds: 250),
                curve: Curves.easeOutCubic,
                alignment: isLending
                    ? Alignment.centerRight
                    : Alignment.centerLeft,
                child: FractionallySizedBox(
                  widthFactor: 0.5,
                  heightFactor: 1,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: context.look.primary,
                      borderRadius: BorderRadius.circular(AppRadius.button),
                    ),
                  ),
                ),
              ),
            ),
            Row(
              children: [
                _side(context, l10n.modeBorrow, false),
                _side(context, l10n.modeLend, true),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _side(BuildContext context, String label, bool lending) => Expanded(
    child: Semantics(
      button: true,
      selected: isLending == lending,
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: () {
          HapticFeedback.selectionClick();
          onLending(lending);
        },
        child: Container(
          constraints: const BoxConstraints(minHeight: 44),
          alignment: Alignment.center,
          child: Text(
            label,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
              color: isLending == lending ? Colors.white : context.look.muted,
            ),
          ),
        ),
      ),
    ),
  );
}
