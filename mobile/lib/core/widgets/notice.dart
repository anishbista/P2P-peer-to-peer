import 'package:flutter/material.dart';

import '../theme/look.dart';
import '../theme/tokens.dart';

/// Short message with an icon on a soft background.
class Notice extends StatelessWidget {
  const Notice(
    this.text, {
    super.key,
    this.icon = Icons.lock_outline,
    this.color,
    this.soft,
  });

  const Notice.error(this.text, {super.key})
    : icon = Icons.error_outline,
      color = AppColors.danger,
      soft = AppColors.dangerSoft;

  final String text;
  final IconData icon;

  /// Null: a calm hint in the colours of the look.
  final Color? color;
  final Color? soft;

  @override
  Widget build(BuildContext context) {
    final color = this.color ?? context.look.link;
    return Container(
      margin: const EdgeInsets.only(bottom: AppSpacing.s4),
      padding: const EdgeInsets.all(AppSpacing.s3),
      decoration: BoxDecoration(
        color: soft ?? context.look.primarySoft,
        borderRadius: BorderRadius.circular(AppRadius.notice),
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
}
