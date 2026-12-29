import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/locale_controller.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../domain/registration.dart';

/// Frame of the pages to get in: a calm light page with Back, "Step x of 10"
/// and the language. The body is a [StepForm] with `isEntry`.
class EntryScaffold extends ConsumerWidget {
  const EntryScaffold({
    super.key,
    required this.body,
    this.stepNumber,
    this.onBack,
  });

  final Widget body;
  final int? stepNumber;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final isNepali = Localizations.localeOf(context).languageCode == 'ne';
    return Scaffold(
      appBar: AppBar(
        backgroundColor: context.look.background,
        scrolledUnderElevation: 0,
        systemOverlayStyle: SystemUiOverlayStyle.light,
        automaticallyImplyLeading: false,
        titleSpacing: AppSpacing.s4,
        title: Row(
          children: [
            if (onBack != null)
              Flexible(
                child: OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    minimumSize: const Size(44, 44),
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.s3,
                    ),
                    foregroundColor: context.look.text,
                    side: BorderSide(color: context.look.border),
                  ),
                  onPressed: onBack,
                  icon: const Icon(Icons.arrow_back, size: 20),
                  label: Text(l10n.backButton, maxLines: 1),
                ),
              ),
            if (stepNumber case final step?)
              Expanded(
                child: Text(
                  l10n.stepProgress(step, RegistrationStep.total),
                  textAlign: onBack == null
                      ? TextAlign.start
                      : TextAlign.center,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
          ],
        ),
        actions: [
          Tooltip(
            message: l10n.changeLanguage,
            child: TextButton.icon(
              icon: const Icon(Icons.language),
              label: Text(isNepali ? 'English' : 'नेपाली'),
              onPressed: () => ref
                  .read(localeProvider.notifier)
                  .choose(isNepali ? 'en' : 'ne'),
            ),
          ),
          const SizedBox(width: AppSpacing.s2),
        ],
      ),
      body: SafeArea(top: false, child: body),
    );
  }
}
