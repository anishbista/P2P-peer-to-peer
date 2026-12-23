import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/app_localizations.dart';
import '../../account/presentation/account_home_screen.dart';
import '../../account/presentation/password_screen.dart';
import '../data/registration_controller.dart';
import '../domain/registration.dart';
import 'registration_scaffold.dart';
import 'status_screen.dart';
import 'steps/biometric_step.dart';
import 'steps/face_step.dart';
import 'steps/income_step.dart';
import 'steps/nid_confirm_step.dart';
import 'steps/nid_upload_step.dart';
import 'steps/personal_step.dart';
import 'steps/review_step.dart';
import 'steps/tds_step.dart';

/// Steps 3 to 10. Shows the server's current step, or an earlier one that the
/// user went back to or chose to edit from the review screen.
class RegistrationFlowScreen extends ConsumerStatefulWidget {
  const RegistrationFlowScreen({super.key, required this.registration});
  final Registration registration;

  @override
  ConsumerState<RegistrationFlowScreen> createState() =>
      _RegistrationFlowScreenState();
}

class _RegistrationFlowScreenState
    extends ConsumerState<RegistrationFlowScreen> {
  /// The earlier step on screen; null means the server's current step.
  RegistrationStep? _earlier;

  /// Opened with "Edit" on the review screen, so return there afterwards.
  bool _fromReview = false;

  @override
  void didUpdateWidget(RegistrationFlowScreen old) {
    super.didUpdateWidget(old);
    if (old.registration != widget.registration) _moveOn();
  }

  /// One step forward, but never past the step the server says is next.
  void _moveOn() {
    final step = _earlier;
    if (step == null) return;
    final next = RegistrationStep.values[step.index + 1];
    final reached = next.index >= widget.registration.currentStep.index;
    _earlier = _fromReview || reached ? null : next;
  }

  void _show(RegistrationStep step, {bool fromReview = false}) => setState(() {
    _earlier = step;
    _fromReview = fromReview;
  });

  void _goBack(RegistrationStep step) {
    if (_earlier != null && _fromReview) {
      setState(() => _earlier = null);
    } else if (step == RegistrationStep.personal) {
      _confirmSignOut();
    } else {
      _show(RegistrationStep.values[step.index - 1]);
    }
  }

  /// Before step 3 is the mobile number, which means signing out.
  Future<void> _confirmSignOut() async {
    final l10n = AppLocalizations.of(context);
    final leave = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.leaveTitle),
        content: Text(l10n.leaveBody),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(l10n.leaveCancel),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(l10n.leaveConfirm),
          ),
        ],
      ),
    );
    if (leave == true && mounted) {
      await ref.read(registrationProvider.notifier).signOut();
    }
  }

  @override
  Widget build(BuildContext context) {
    final registration = widget.registration;
    final step = _earlier ?? registration.currentStep;
    if (step == RegistrationStep.done) {
      return switch (registration) {
        Registration(status: RegistrationStatus.approved, hasPassword: false) =>
          const PasswordScreen(),
        Registration(status: RegistrationStatus.approved) => AccountHomeScreen(
          registration: registration,
        ),
        _ => StatusScreen(registration: registration),
      };
    }
    // Nothing can be changed once the application is submitted.
    final canGoBack = registration.status == RegistrationStatus.inProgress;
    return PopScope(
      canPop: !canGoBack,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _goBack(step);
      },
      child: RegistrationScaffold(
        stepNumber: step.number,
        onBack: canGoBack ? () => _goBack(step) : null,
        // The key gives each step fresh fields and scroll position.
        body: KeyedSubtree(key: ValueKey(step), child: _body(step)),
      ),
    );
  }

  Widget _body(RegistrationStep step) {
    final registration = widget.registration;
    final onKeep = registration.completedSteps.contains(step)
        ? () => setState(_moveOn)
        : null;
    return switch (step) {
      RegistrationStep.personal => PersonalStep(initial: registration.personal),
      RegistrationStep.nidUpload => NidUploadStep(onKeep: onKeep),
      RegistrationStep.nidConfirm => NidConfirmStep(initial: registration.nid!),
      RegistrationStep.face => FaceStep(onKeep: onKeep),
      RegistrationStep.income => IncomeStep(initial: registration.income),
      RegistrationStep.tds => TdsStep(initial: registration.tds),
      RegistrationStep.review || RegistrationStep.done => ReviewStep(
        registration: registration,
        onEdit: (step) => _show(step, fromReview: true),
      ),
      RegistrationStep.biometric => const BiometricStep(),
    };
  }
}
