import 'package:flutter/material.dart';

import '../theme/tokens.dart';

class StatusBadge extends StatelessWidget {
  const StatusBadge(this.status, {super.key});
  final AppStatus status;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.s3,
        vertical: 2,
      ),
      decoration: BoxDecoration(
        color: status.soft,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.circle, size: AppSpacing.s2, color: status.color),
          const SizedBox(width: AppSpacing.s2),
          Text(
            status.label,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: status.color,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}
