import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';

typedef HomeTab = ({IconData icon, IconData chosen, String label});

/// The floating bar at the bottom: the tabs, and [onNew] as a round button in
/// the middle.
class HomeBar extends StatelessWidget {
  const HomeBar({
    super.key,
    required this.tabs,
    required this.current,
    required this.onChoose,
    required this.newLabel,
    this.onNew,
  });

  final List<HomeTab> tabs;
  final int current;
  final ValueChanged<int> onChoose;
  final String newLabel;

  /// Null for someone who can neither borrow nor lend.
  final VoidCallback? onNew;

  @override
  Widget build(BuildContext context) {
    final middle = tabs.length ~/ 2;
    return SafeArea(
      top: false,
      minimum: const EdgeInsets.fromLTRB(
        AppSpacing.s4,
        0,
        AppSpacing.s4,
        AppSpacing.s3,
      ),
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppRadius.sheet),
          border: Border.all(color: context.look.border),
          boxShadow: [
            BoxShadow(
              color: context.look.night.withValues(alpha: 0.14),
              blurRadius: 24,
              offset: const Offset(0, 8),
            ),
          ],
        ),
        child: Material(
          type: MaterialType.transparency,
          child: Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.s1,
              vertical: AppSpacing.s2,
            ),
            // The bar keeps its height with large text; the names are also
            // read aloud and shown on a long press.
            child: MediaQuery.withClampedTextScaling(
              maxScaleFactor: 1.15,
              child: Row(
                children: [
                  for (final (index, tab) in tabs.indexed) ...[
                    if (index == middle && onNew != null) _newButton(context),
                    Expanded(child: _tab(context, index, tab)),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _newButton(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(horizontal: AppSpacing.s1),
    child: Tooltip(
      message: newLabel,
      child: Semantics(
        button: true,
        label: newLabel,
        child: Ink(
          width: 52,
          height: 52,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: context.look.isWoven
                  ? [context.look.primary, context.look.night]
                  : const [Color(0xFF488AC6), Color(0xFF2B65A0)],
            ),
          ),
          child: InkWell(
            customBorder: const CircleBorder(),
            onTap: () {
              HapticFeedback.lightImpact();
              onNew!();
            },
            child: const Icon(Icons.add, color: Colors.white, size: 28),
          ),
        ),
      ),
    ),
  );

  Widget _tab(BuildContext context, int index, HomeTab tab) {
    final isChosen = index == current;
    final color = isChosen ? context.look.primary : context.look.muted;
    return Tooltip(
      message: tab.label,
      excludeFromSemantics: true,
      child: Semantics(
        selected: isChosen,
        button: true,
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.notice),
          onTap: () {
            HapticFeedback.selectionClick();
            onChoose(index);
          },
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                curve: Curves.easeOutCubic,
                width: isChosen ? 52 : 32,
                height: 32,
                decoration: BoxDecoration(
                  color: isChosen
                      ? context.look.primary
                      : context.look.primary.withValues(alpha: 0),
                  borderRadius: BorderRadius.circular(AppSpacing.s4),
                ),
                child: Icon(
                  isChosen ? tab.chosen : tab.icon,
                  size: 22,
                  color: isChosen ? Colors.white : context.look.muted,
                ),
              ),
              FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  tab.label,
                  maxLines: 1,
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    fontSize: 12,
                    color: color,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
