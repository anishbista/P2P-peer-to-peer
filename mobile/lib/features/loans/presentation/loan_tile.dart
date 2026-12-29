import 'package:flutter/material.dart';

import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/status_badge.dart';

/// One loan in a list, for borrowers and lenders.
class LoanTile extends StatelessWidget {
  const LoanTile({
    super.key,
    required this.icon,
    required this.title,
    required this.amount,
    required this.badge,
    required this.colour,
    required this.onTap,
    this.help,
  });

  final IconData icon;
  final String title;
  final String amount;
  final String badge;
  final AppStatus colour;
  final String? help;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              IconBadge(icon),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: text.bodySmall),
                    Text(amount, style: text.titleMedium),
                    if (help case final help?)
                      Text(help, style: text.bodySmall),
                    const SizedBox(height: AppSpacing.s2),
                    StatusBadge(colour, label: badge),
                  ],
                ),
              ),
              Icon(Icons.chevron_right, color: context.look.muted),
            ],
          ),
        ),
      ),
    );
  }
}
