import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/device/biometric_auth.dart';
import '../../../../core/theme/tokens.dart';
import '../../../../core/widgets/icon_badge.dart';
import '../../../../core/widgets/notice.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class BiometricStep extends ConsumerStatefulWidget {
  const BiometricStep({super.key});

  @override
  ConsumerState<BiometricStep> createState() => _BiometricStepState();
}

class _BiometricStepState extends ConsumerState<BiometricStep> {
  String? _message;

  Future<void> _enable() async {
    final l10n = AppLocalizations.of(context);
    final biometrics = ref.read(biometricAuthProvider);
    setState(() => _message = null);
    if (!await biometrics.isAvailable()) {
      if (mounted) setState(() => _message = l10n.biometricUnavailable);
      return;
    }
    if (!await biometrics.authenticate(l10n.biometricReason)) {
      if (mounted) setState(() => _message = l10n.biometricFailed);
      return;
    }
    await ref.read(registrationProvider.notifier).setBiometric(enabled: true);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return StepForm(
      icon: stepIcon(RegistrationStep.biometric),
      title: l10n.stepBiometric,
      help: l10n.biometricHelp,
      submitLabel: l10n.biometricEnable,
      onSubmit: _enable,
      secondaryLabel: l10n.skipButton,
      onSecondary: () =>
          ref.read(registrationProvider.notifier).setBiometric(enabled: false),
      children: [
        const SizedBox(height: AppSpacing.s4),
        const Center(child: IconBadge(Icons.fingerprint, large: true)),
        const SizedBox(height: AppSpacing.s6),
        if (_message != null) Notice.error(_message!),
      ],
    );
  }
}
