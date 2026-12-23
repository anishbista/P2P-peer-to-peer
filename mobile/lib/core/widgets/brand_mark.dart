import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Two linked diamonds: one person to another. The web copy is img/mark.svg.
class BrandMark extends StatelessWidget {
  const BrandMark({
    super.key,
    this.height = 24,
    this.color = Colors.white,
    this.first = AppColors.copper,
  });

  final double height;

  /// Colours of the second and first diamond.
  final Color color;
  final Color first;

  @override
  Widget build(BuildContext context) => CustomPaint(
    size: Size(height * 1.5, height),
    painter: _MarkPainter(color, first),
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
