import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Upright icon in a rounded diamond. The large one has two outer lines.
class IconBadge extends StatelessWidget {
  const IconBadge(
    this.icon, {
    super.key,
    this.large = false,
    this.onField = false,
    this.color = AppColors.primary,
    this.soft = AppColors.primarySoft,
  });

  final IconData icon;
  final bool large;

  /// Copper outline for use on the dark woven field.
  final bool onField;
  final Color color;
  final Color soft;

  @override
  Widget build(BuildContext context) {
    final line = onField ? AppColors.copper : color;
    final size = large ? 136.0 : 48.0;
    Widget diamond(double width, {double alpha = 0, bool filled = false}) =>
        Transform.rotate(
          angle: math.pi / 4,
          child: Container(
            width: width / math.sqrt2,
            height: width / math.sqrt2,
            decoration: BoxDecoration(
              color: filled
                  ? (onField ? line.withValues(alpha: 0.14) : soft)
                  : null,
              border: alpha == 0
                  ? null
                  : Border.all(color: line.withValues(alpha: alpha)),
              borderRadius: BorderRadius.circular(width / 8),
            ),
          ),
        );
    return SizedBox.square(
      dimension: size,
      child: Stack(
        alignment: Alignment.center,
        children: [
          if (large) ...[
            diamond(136, alpha: 0.3),
            diamond(116, alpha: 0.6),
            diamond(96, filled: true),
          ] else
            diamond(48, filled: true, alpha: onField ? 0.7 : 0),
          Icon(icon, size: large ? 40 : 22, color: line),
        ],
      ),
    );
  }
}
