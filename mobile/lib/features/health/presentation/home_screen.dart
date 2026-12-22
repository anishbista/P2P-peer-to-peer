import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/status_badge.dart';
import '../data/health_repository.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final health = ref.watch(healthProvider);
    final text = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(title: const Text('P2P')),
      body: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.s4),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text('P2P prototype', style: text.headlineMedium),
                const SizedBox(height: AppSpacing.s3),
                Row(
                  children: [
                    Text('Backend status: ', style: text.bodySmall),
                    health.when(
                      data: (h) => StatusBadge(
                        h.isOk ? AppStatus.completed : AppStatus.failed,
                      ),
                      loading: () => const StatusBadge(AppStatus.pending),
                      error: (_, _) => const StatusBadge(AppStatus.failed),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
