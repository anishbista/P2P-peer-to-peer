import 'package:flutter/material.dart';

import '../theme/tokens.dart';

class StatusBadge extends StatelessWidget {
  const StatusBadge(this.status, {super.key});
  final AppStatus status;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.s2,
        vertical: 2,
      ),
      decoration: BoxDecoration(
        color: status.color,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        status.label,
        style: const TextStyle(fontSize: 13, color: Colors.white),
      ),
    );
  }
}
