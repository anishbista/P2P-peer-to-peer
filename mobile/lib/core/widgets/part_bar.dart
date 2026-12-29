import 'package:flutter/material.dart';

import '../format/money.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';

/// How much of an amount is there already, as a bar with [label] below it.
class PartBar extends StatelessWidget {
  const PartBar({
    super.key,
    required this.part,
    required this.whole,
    required this.label,
  });

  final BigInt part;
  final BigInt whole;
  final String label;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      LinearProgressIndicator(
        value: percentOf(part, whole) / 100,
        minHeight: AppSpacing.s2,
        borderRadius: BorderRadius.circular(AppSpacing.s1),
        color: context.look.link,
        backgroundColor: context.look.mutedSoft,
      ),
      const SizedBox(height: AppSpacing.s1),
      Text(label, style: Theme.of(context).textTheme.bodySmall),
    ],
  );
}
