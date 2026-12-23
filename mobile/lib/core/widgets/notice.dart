import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Short message with an icon on a soft background.
class Notice extends StatelessWidget {
  const Notice(
    this.text, {
    super.key,
    this.icon = Icons.lock_outline,
    this.color = AppColors.primary,
    this.soft = AppColors.primarySoft,
  });

  const Notice.error(this.text, {super.key})
    : icon = Icons.error_outline,
      color = AppColors.danger,
      soft = AppColors.dangerSoft;

  final String text;
  final IconData icon;
  final Color color;
  final Color soft;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.only(bottom: AppSpacing.s4),
    padding: const EdgeInsets.all(AppSpacing.s3),
    decoration: BoxDecoration(
      color: soft,
      borderRadius: BorderRadius.circular(AppRadius.button),
    ),
    child: Row(
      children: [
        Icon(icon, color: color, size: 22),
        const SizedBox(width: AppSpacing.s3),
        Expanded(
          child: Text(
            text,
            style: Theme.of(
              context,
            ).textTheme.bodyLarge?.copyWith(color: color),
          ),
        ),
      ],
    ),
  );
}
