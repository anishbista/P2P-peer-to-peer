import 'package:flutter/material.dart';

import '../theme/tokens.dart';
import 'weave.dart';

/// The woven night field as a card, for the one most important thing on a
/// page. Three bands of light slide in over the cloth when it appears.
class FieldCard extends StatelessWidget {
  const FieldCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(AppSpacing.s5),
  });

  final Widget child;
  final EdgeInsets padding;

  /// The two buttons that fit on it: the important one, then the other.
  static final mainButton = FilledButton.styleFrom(
    backgroundColor: AppColors.surface,
    foregroundColor: AppColors.night,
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
      gradient: const LinearGradient(
        begin: Alignment.bottomLeft,
        end: Alignment.topRight,
        colors: [AppColors.night, AppColors.primary],
      ),
    ),
    child: Stack(
      children: [
        const Positioned.fill(
          child: RepaintBoundary(
            child: CustomPaint(
              painter: WeavePainter(
                thread: Color(0x14FFFFFF),
                centre: Color(0x66E9A06B),
              ),
            ),
          ),
        ),
        Positioned.fill(
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: 1),
            duration: MediaQuery.disableAnimationsOf(context)
                ? Duration.zero
                : const Duration(milliseconds: 1200),
            curve: Curves.easeOutCubic,
            builder: (_, t, _) => CustomPaint(painter: _LightPainter(t)),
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

class _LightPainter extends CustomPainter {
  const _LightPainter(this.t);

  /// 0: outside on the left. 1: in place on the right.
  final double t;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final lean = size.height * 0.35;
    for (final (place, width, alpha) in const [
      (0.62, 0.14, 0.05),
      (0.80, 0.05, 0.09),
      (0.90, 0.16, 0.06),
    ]) {
      final x = size.width * (place * t - (1 - t) * 0.4);
      final wide = size.width * width;
      canvas.drawPath(
        Path()..addPolygon([
          Offset(x + lean, 0),
          Offset(x + lean + wide, 0),
          Offset(x + wide, size.height),
          Offset(x, size.height),
        ], true),
        Paint()..color = Colors.white.withValues(alpha: alpha),
      );
    }
  }

  @override
  bool shouldRepaint(_LightPainter old) => old.t != t;
}
