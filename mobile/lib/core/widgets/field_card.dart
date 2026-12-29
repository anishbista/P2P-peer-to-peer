import 'package:flutter/material.dart';

import '../theme/look.dart';
import '../theme/tokens.dart';
import 'weave.dart';

/// The dark field as a card, for the one most important thing on a
/// page. Three bands of light slide in over it when it appears.
class FieldCard extends StatelessWidget {
  const FieldCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(AppSpacing.s5),
  });

  final Widget child;
  final EdgeInsets padding;

  /// The two buttons that fit on it: the important one, then the other.
  static ButtonStyle mainButton(BuildContext context) => FilledButton.styleFrom(
    backgroundColor: AppColors.surface,
    foregroundColor: context.look.night,
  );
  static final otherButton = OutlinedButton.styleFrom(
    backgroundColor: Colors.white.withValues(alpha: 0.12),
    foregroundColor: Colors.white,
    side: BorderSide(color: Colors.white.withValues(alpha: 0.35)),
  );

  @override
  Widget build(BuildContext context) => Container(
    clipBehavior: Clip.antiAlias,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(AppRadius.card),
      gradient: LinearGradient(
        begin: Alignment.bottomLeft,
        end: Alignment.topRight,
        colors: [context.look.night, context.look.cardHigh],
      ),
    ),
    child: Stack(
      children: [
        if (context.look.isWoven)
          Positioned.fill(
            child: RepaintBoundary(
              child: CustomPaint(painter: clothOf(context.look)),
            ),
          ),
        Positioned.fill(
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: 1),
            duration: MediaQuery.disableAnimationsOf(context)
                ? Duration.zero
                : const Duration(milliseconds: 1200),
            curve: Curves.easeOutCubic,
            builder: (_, t, _) => CustomPaint(painter: LightPainter(t)),
          ),
        ),
        Material(
          type: MaterialType.transparency,
          child: Padding(padding: padding, child: child),
        ),
      ],
    ),
  );
}
