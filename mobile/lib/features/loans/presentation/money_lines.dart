import 'package:flutter/material.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/status_badge.dart';

/// One line: what and when on the left, the amount on the right.
typedef MoneyLine = ({
  String title,
  String help,
  String amount,
  ({AppStatus colour, String label})? badge,
});

/// Payments one below the other, in one card.
class MoneyLines extends StatelessWidget {
  const MoneyLines(this.lines, {super.key});
  final List<MoneyLine> lines;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: Column(
        children: [
          for (final (index, line) in lines.indexed) ...[
            if (index > 0) const Divider(),
            Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSpacing.s4,
                vertical: AppSpacing.s3,
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    flex: 3,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(line.title, style: text.bodyLarge),
                        Text(line.help, style: text.bodySmall),
                      ],
                    ),
                  ),
                  const SizedBox(width: AppSpacing.s3),
                  Expanded(
                    flex: 2,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          line.amount,
                          textAlign: TextAlign.end,
                          style: text.titleMedium,
                        ),
                        if (line.badge case final badge?) ...[
                          const SizedBox(height: AppSpacing.s1),
                          StatusBadge(badge.colour, label: badge.label),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
