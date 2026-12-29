import 'package:flutter/material.dart';

import '../format/money.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';

/// Moves a part of a page up into place once. A higher [order] comes later.
/// Only for pages without the woven field behind them, because it also fades.
class RiseIn extends StatelessWidget {
  const RiseIn({super.key, this.order = 0, required this.child});
  final int order;
  final Widget child;

  static const _wait = 60;
  static const _move = 350;

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) return child;
    final total = order * _wait + _move;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: total),
      curve: Interval(order * _wait / total, 1, curve: Curves.easeOutCubic),
      builder: (context, t, child) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, AppSpacing.s5 * (1 - t)),
          child: child,
        ),
      ),
      child: child,
    );
  }
}

/// A card that gives way a little under the finger.
class TapCard extends StatefulWidget {
  const TapCard({
    super.key,
    required this.onTap,
    required this.child,
    this.color = AppColors.surface,
    this.border,
    this.padding = const EdgeInsets.all(AppSpacing.s4),
  });

  final VoidCallback onTap;
  final Widget child;
  final Color color;
  final Color? border;
  final EdgeInsets padding;

  @override
  State<TapCard> createState() => _TapCardState();
}

class _TapCardState extends State<TapCard> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) => AnimatedScale(
    scale: _pressed && !MediaQuery.disableAnimationsOf(context) ? 0.97 : 1,
    duration: const Duration(milliseconds: 120),
    child: Card(
      color: widget.color,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        side: BorderSide(color: widget.border ?? context.look.border),
        borderRadius: BorderRadius.circular(AppRadius.card),
      ),
      child: InkWell(
        onTap: widget.onTap,
        onHighlightChanged: (pressed) => setState(() => _pressed = pressed),
        child: Padding(padding: widget.padding, child: widget.child),
      ),
    ),
  );
}

/// An amount that counts up from zero when it appears. It always ends on the
/// exact amount, and a screen reader only hears that one.
class CountUp extends StatelessWidget {
  const CountUp(this.amount, {super.key, this.style});
  final String amount;
  final TextStyle? style;

  static const _parts = 10000;

  @override
  Widget build(BuildContext context) {
    final whole = toPaisa(amount);
    final exact = formatMoney(amount);
    if (whole == null || MediaQuery.disableAnimationsOf(context)) {
      return Text(exact, style: style);
    }
    return TweenAnimationBuilder<double>(
      key: ValueKey(amount),
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 900),
      curve: Curves.easeOutCubic,
      builder: (context, t, _) => Text(
        t == 1
            ? exact
            : formatMoney(
                fromPaisa(
                  whole *
                      BigInt.from((t * _parts).round()) ~/
                      BigInt.from(_parts),
                ),
              ),
        semanticsLabel: exact,
        style: style,
      ),
    );
  }
}

/// One small part for each instalment. The paid ones fill from the left.
class SegmentBar extends StatelessWidget {
  const SegmentBar({super.key, required this.done, required this.of});
  final int done;
  final int of;

  /// More parts than this would be too thin to see.
  static const _most = 12;

  @override
  Widget build(BuildContext context) {
    if (of == 0) return const SizedBox.shrink();
    final parts = of > _most ? _most : of;
    final filled = done * parts ~/ of;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: filled.toDouble()),
      duration: MediaQuery.disableAnimationsOf(context)
          ? Duration.zero
          : const Duration(milliseconds: 900),
      curve: Curves.easeOutCubic,
      builder: (context, value, _) => Row(
        children: [
          for (var part = 0; part < parts; part++) ...[
            if (part > 0) const SizedBox(width: AppSpacing.s1),
            Expanded(
              child: LinearProgressIndicator(
                value: (value - part).clamp(0, 1).toDouble(),
                minHeight: 6,
                borderRadius: BorderRadius.circular(3),
                color: context.look.link,
                backgroundColor: context.look.mutedSoft,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// Two parts beside each other, or one below the other when it is tight:
/// on a narrow phone or with large text.
class SideBySide extends StatelessWidget {
  const SideBySide(this.first, this.second, {super.key, this.gap = 12});
  final Widget first;
  final Widget second;
  final double gap;

  @override
  Widget build(BuildContext context) {
    final isTight =
        MediaQuery.sizeOf(context).width < 340 ||
        MediaQuery.textScalerOf(context).scale(10) > 12.5;
    if (isTight) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          first,
          SizedBox(height: gap),
          second,
        ],
      );
    }
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: first),
          SizedBox(width: gap),
          Expanded(child: second),
        ],
      ),
    );
  }
}
