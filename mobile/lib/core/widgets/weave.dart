import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme/tokens.dart';

/// The dark woven background at the top of every page.
class WovenField extends StatelessWidget {
  const WovenField({super.key, this.child});
  final Widget? child;

  @override
  Widget build(BuildContext context) => AnnotatedRegion<SystemUiOverlayStyle>(
    value: SystemUiOverlayStyle.light,
    child: DecoratedBox(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.bottomLeft,
          end: Alignment.topRight,
          colors: [AppColors.night, AppColors.nightHigh],
        ),
      ),
      child: RepaintBoundary(
        child: CustomPaint(
          painter: const WeavePainter(
            thread: Color(0x14FFFFFF),
            centre: Color(0x66E9A06B),
          ),
          child: child,
        ),
      ),
    ),
  );
}

/// Dhaka cloth pattern of stepped diamonds that fades in from the left.
/// The tile is described in docs/DESIGN.md; the web copy is img/weave.svg.
class WeavePainter extends CustomPainter {
  const WeavePainter({required this.thread, required this.centre});

  final Color thread;
  final Color centre;

  static const _cell = 3.0;
  static const _tile = 14;
  static const _fadeSteps = 6;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final columns = (size.width / _cell).ceil();
    final rows = (size.height / _cell).ceil();
    // One path per opacity level keeps this to a dozen draw calls.
    final threads = List.generate(_fadeSteps, (_) => Path());
    final centres = List.generate(_fadeSteps, (_) => Path());
    for (var x = 0; x < columns; x++) {
      final fade = ((x / columns * 1.4 - 0.4) * _fadeSteps).floor();
      if (fade < 0) continue;
      final step = fade.clamp(0, _fadeSteps - 1);
      for (var y = 0; y < rows; y++) {
        final d = (x % _tile - 7).abs() + (y % _tile - 7).abs();
        final path = d == 0 || d == 2
            ? centres[step]
            : d == 5 || d == 6 || d >= 12
            ? threads[step]
            : null;
        path?.addRect(Rect.fromLTWH(x * _cell, y * _cell, _cell, _cell));
      }
    }
    for (var i = 0; i < _fadeSteps; i++) {
      final strength = (i + 1) / _fadeSteps;
      for (final (path, color) in [
        (threads[i], thread),
        (centres[i], centre),
      ]) {
        final paint = Paint()
          ..isAntiAlias = false
          ..color = color.withValues(alpha: color.a * strength);
        canvas.drawPath(path, paint);
      }
    }
  }

  @override
  bool shouldRepaint(WeavePainter old) =>
      old.thread != thread || old.centre != centre;
}

/// A woven border: one row of diamonds between two lines.
class WeaveBand extends StatelessWidget {
  const WeaveBand({super.key, this.color = AppColors.copper});
  final Color color;

  @override
  Widget build(BuildContext context) => SizedBox(
    height: 18,
    width: double.infinity,
    child: CustomPaint(painter: _BandPainter(color)),
  );
}

class _BandPainter extends CustomPainter {
  const _BandPainter(this.color);
  final Color color;

  static const _cell = 2.0;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final path = Path()
      ..addRect(Rect.fromLTWH(0, 0, size.width, _cell))
      ..addRect(Rect.fromLTWH(0, 8 * _cell, size.width, _cell));
    for (var x = 0; x * _cell < size.width; x++) {
      for (var y = 1; y < 8; y++) {
        final d = (x % 12 - 6).abs() + (y - 4).abs();
        if (d <= 1 || d == 3 || (x % 12 == 0 && y == 4)) {
          path.addRect(Rect.fromLTWH(x * _cell, y * _cell, _cell, _cell));
        }
      }
    }
    canvas.drawPath(
      path,
      Paint()
        ..isAntiAlias = false
        ..color = color,
    );
  }

  @override
  bool shouldRepaint(_BandPainter old) => old.color != color;
}
