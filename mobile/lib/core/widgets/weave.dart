import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme/look.dart';
import '../theme/tokens.dart';

/// The dark woven background at the top of every page.
class WovenField extends StatelessWidget {
  const WovenField({super.key, this.child});
  final Widget? child;

  @override
  Widget build(BuildContext context) => AnnotatedRegion<SystemUiOverlayStyle>(
    value: SystemUiOverlayStyle.light,
    child: DecoratedBox(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.bottomLeft,
          end: Alignment.topRight,
          colors: [context.look.night, context.look.nightHigh],
        ),
      ),
      child: RepaintBoundary(
        child: CustomPaint(painter: clothOf(context.look), child: child),
      ),
    ),
  );
}

/// What lies on a dark surface: the weave, or soft bands of light.
CustomPainter clothOf(Look look) => look.isWoven
    ? WeavePainter(
        thread: const Color(0x14FFFFFF),
        centre: look.copper.withValues(alpha: 0.4),
      )
    : const LightPainter(1);

/// Three leaning bands of light. They slide in from the left while [t] goes
/// from 0 to 1.
class LightPainter extends CustomPainter {
  const LightPainter(this.t);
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
  bool shouldRepaint(LightPainter old) => old.t != t;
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

/// A woven border: one row of diamonds between two lines. In the blue look a
/// plain line.
class WeaveBand extends StatelessWidget {
  const WeaveBand({super.key, this.color});

  /// Null: the thread of the look.
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final look = context.look, color = this.color ?? look.copper;
    return SizedBox(
      height: look.isWoven ? 18 : AppSpacing.s1,
      width: double.infinity,
      child: look.isWoven
          ? CustomPaint(painter: _BandPainter(color))
          : ColoredBox(color: color),
    );
  }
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
