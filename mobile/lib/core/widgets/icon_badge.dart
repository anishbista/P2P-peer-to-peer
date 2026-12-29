import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/look.dart';

/// Upright icon in a rounded diamond; in the blue look in a rounded square.
/// The large one has two outer lines.
class IconBadge extends StatelessWidget {
  const IconBadge(
    this.icon, {
    super.key,
    this.large = false,
    this.onField = false,
  });

  final IconData icon;
  final bool large;

  /// Outline in the colour of the thread, for the dark field.
  final bool onField;

  @override
  Widget build(BuildContext context) {
    final look = context.look;
    final line = onField ? look.copper : look.link;
    final size = large ? 136.0 : 48.0;
    return SizedBox.square(
      dimension: size,
      child: Stack(
        alignment: Alignment.center,
        children: [
          if (large) ...[
            _shape(look, line, 136, alpha: 0.3),
            _shape(look, line, 116, alpha: 0.6),
            _shape(look, line, 96, filled: true),
          ] else
            _shape(look, line, 48, filled: true, alpha: onField ? 0.7 : 0),
          Icon(icon, size: large ? 40 : 22, color: line),
        ],
      ),
    );
  }

  Widget _shape(
    Look look,
    Color line,
    double width, {
    double alpha = 0,
    bool filled = false,
  }) {
    final side = look.isWoven ? width / math.sqrt2 : width;
    final box = Container(
      width: side,
      height: side,
      decoration: BoxDecoration(
        color: filled
            ? (onField ? line.withValues(alpha: 0.14) : look.primarySoft)
            : null,
        border: alpha == 0
            ? null
            : Border.all(color: line.withValues(alpha: alpha)),
        borderRadius: BorderRadius.circular(switch ((look.isWoven, large)) {
          (true, _) => width / 8,
          (false, true) => width / 2,
          (false, false) => 14,
        }),
      ),
    );
    return look.isWoven
        ? Transform.rotate(angle: math.pi / 4, child: box)
        : box;
  }
}
