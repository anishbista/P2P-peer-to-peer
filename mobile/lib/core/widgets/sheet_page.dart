import 'package:flutter/material.dart';

import '../theme/look.dart';
import '../theme/tokens.dart';
import 'icon_badge.dart';

/// The layout of every screen: [hero] on the woven field, then a light sheet
/// that rises over it and fills the rest of the page.
class SheetPage extends StatelessWidget {
  const SheetPage({super.key, required this.hero, required this.child});

  final Widget hero;
  final Widget child;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.s5,
            AppSpacing.s3,
            AppSpacing.s5,
            AppSpacing.s5,
          ),
          child: hero,
        ),
        CustomPaint(
          painter: _SheetPainter(context.look.background),
          child: Padding(
            padding: EdgeInsets.fromLTRB(
              AppSpacing.s4,
              AppSpacing.s5,
              AppSpacing.s4,
              AppSpacing.s5 + MediaQuery.paddingOf(context).bottom,
            ),
            // Ink effects need a Material above the sheet's colour.
            child: Material(
              type: MaterialType.transparency,
              child: _Rise(child: child),
            ),
          ),
        ),
      ],
    ),
  );
}

/// Paints the sheet past its own height, so it reaches the bottom of the
/// screen when the content is short.
class _SheetPainter extends CustomPainter {
  const _SheetPainter(this.color);
  final Color color;

  static const _extra = 2000.0;

  @override
  void paint(Canvas canvas, Size size) => canvas.drawRRect(
    RRect.fromRectAndCorners(
      Offset.zero & Size(size.width, size.height + _extra),
      topLeft: const Radius.circular(AppRadius.sheet),
      topRight: const Radius.circular(AppRadius.sheet),
    ),
    Paint()..color = color,
  );

  @override
  bool shouldRepaint(_SheetPainter old) => old.color != color;
}

/// Moves the sheet's content up into place once, when the page opens.
class _Rise extends StatelessWidget {
  const _Rise({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 350),
      curve: Curves.easeOutCubic,
      builder: (context, t, child) => Transform.translate(
        offset: Offset(0, AppSpacing.s5 * (1 - t)),
        child: child,
      ),
      child: child,
    );
  }
}

/// Title and short help in white, with an outlined badge beside them.
class PageHeading extends StatelessWidget {
  const PageHeading({
    super.key,
    required this.icon,
    required this.title,
    this.help,
  });

  final IconData icon;
  final String title;
  final String? help;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                title,
                style: text.headlineMedium?.copyWith(color: Colors.white),
              ),
            ),
            const SizedBox(width: AppSpacing.s3),
            IconBadge(icon, onField: true),
          ],
        ),
        if (help != null)
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.s1),
            child: Text(
              help!,
              style: text.bodyLarge?.copyWith(
                color: Colors.white.withValues(alpha: 0.8),
              ),
            ),
          ),
      ],
    );
  }
}
