import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/locale_controller.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/weave.dart';

/// First screen. Shows both languages at once because none is chosen yet.
class LanguageScreen extends ConsumerWidget {
  const LanguageScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locale = ref.read(localeProvider.notifier);
    final text = Theme.of(context).textTheme;
    return WovenField(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: SafeArea(
          bottom: false,
          child: SheetPage(
            hero: Column(
              children: [
                const SizedBox(height: AppSpacing.s6 * 2),
                const BrandMark(height: 80),
                const SizedBox(height: AppSpacing.s4),
                Text(
                  'P2P',
                  style: text.displaySmall?.copyWith(color: Colors.white),
                ),
                const SizedBox(height: AppSpacing.s4),
                const SizedBox(width: 192, child: WeaveBand()),
                const SizedBox(height: AppSpacing.s4),
                Text(
                  'मान्छेबाट मान्छेलाई ऋण\nLending from person to person',
                  textAlign: TextAlign.center,
                  style: text.bodyLarge?.copyWith(
                    color: Colors.white.withValues(alpha: 0.85),
                  ),
                ),
                const SizedBox(height: AppSpacing.s6),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const SizedBox(height: AppSpacing.s2),
                Text(
                  'भाषा छान्नुहोस्\nChoose your language',
                  textAlign: TextAlign.center,
                  style: text.titleLarge,
                ),
                const SizedBox(height: AppSpacing.s5),
                FilledButton(
                  onPressed: () => locale.choose('ne'),
                  child: const Text('नेपाली'),
                ),
                const SizedBox(height: AppSpacing.s3),
                OutlinedButton(
                  onPressed: () => locale.choose('en'),
                  child: const Text('English'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
