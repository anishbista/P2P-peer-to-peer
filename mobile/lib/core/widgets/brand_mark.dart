import 'package:flutter/material.dart';

import '../theme/look.dart';
import '../theme/tokens.dart';

/// Two linked diamonds: one person to another. In the blue look the mark of
/// banknbox, always in its own colours. The web copies are img/mark.svg and
/// img/mark-blue.svg.
class BrandMark extends StatelessWidget {
  const BrandMark({
    super.key,
    this.height = 24,
    this.color = Colors.white,
    this.first,
  });

  final double height;

  /// Colours of the second and first diamond.
  final Color color;
  final Color? first;

  @override
  Widget build(BuildContext context) => context.look.isWoven
      ? CustomPaint(
          size: Size(height * 1.5, height),
          painter: _MarkPainter(color, first ?? context.look.copper),
        )
      : CustomPaint(
          size: Size(height * 52 / 70, height),
          painter: const _BlueMarkPainter(),
        );
}

class _MarkPainter extends CustomPainter {
  const _MarkPainter(this.color, this.first);
  final Color color;
  final Color first;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.height / 32);
    Path diamond(double x) => Path()
      ..moveTo(x, 3)
      ..lineTo(x + 13, 16)
      ..lineTo(x, 29)
      ..lineTo(x - 13, 16)
      ..close();
    Paint line(Color color) => Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..strokeJoin = StrokeJoin.round;
    canvas
      ..drawPath(diamond(16), line(first))
      ..drawPath(diamond(32), line(color))
      // The first passes over at the top crossing and under at the bottom one.
      ..drawLine(const Offset(21, 8), const Offset(26, 13), line(first));
  }

  @override
  bool shouldRepaint(_MarkPainter old) =>
      old.color != color || old.first != first;
}

class _BlueMarkPainter extends CustomPainter {
  const _BlueMarkPainter();

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.height / 70);
    void half() => canvas
      ..drawPath(
        Path()..addPolygon(const [
          Offset.zero,
          Offset(25, 22),
          Offset(10, 35),
          Offset(0, 27),
        ], true),
        Paint()..color = const Color(0xFF4081C0),
      )
      ..drawPath(
        Path()
          ..lineTo(32, 0)
          ..lineTo(48.5, 14.5)
          ..quadraticBezierTo(55, 21.5, 48.5, 28)
          ..lineTo(40, 35)
          ..close(),
        Paint()..color = const Color(0xFF64BEE0),
      );
    half();
    canvas
      ..save()
      ..translate(0, 70)
      ..scale(1, -1);
    half();
    canvas
      ..restore()
      ..drawPath(
        Path()..addPolygon(const [
          Offset(25, 22),
          Offset(40, 35),
          Offset(25, 48),
          Offset(10, 35),
        ], true),
        Paint()..color = const Color(0xFF1D1D53),
      );
  }

  @override
  bool shouldRepaint(_BlueMarkPainter old) => false;
}

/// The mark with the name beside it.
class BrandName extends StatelessWidget {
  const BrandName({super.key});

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      const BrandMark(),
      const SizedBox(width: AppSpacing.s2),
      Flexible(
        child: Text(
          'P2P',
          softWrap: false,
          overflow: TextOverflow.fade,
          style: Theme.of(context).textTheme.titleMedium?.copyWith(
            color: Colors.white,
            fontSize: 20,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    ],
  );
}
