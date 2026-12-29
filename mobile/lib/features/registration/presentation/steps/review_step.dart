import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/look.dart';
import '../../../../core/theme/tokens.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class ReviewStep extends ConsumerStatefulWidget {
  const ReviewStep({
    super.key,
    required this.registration,
    required this.onEdit,
  });

  final Registration registration;
  final ValueChanged<RegistrationStep> onEdit;

  @override
  ConsumerState<ReviewStep> createState() => _ReviewStepState();
}

class _ReviewStepState extends ConsumerState<ReviewStep> {
  bool _declared = false;

  Future<void> _submit() => ref
      .read(registrationProvider.notifier)
      .save((repository) => repository.submit(declarationAccepted: _declared));

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return StepForm(
      icon: stepIcon(RegistrationStep.review),
      title: l10n.stepReview,
      help: l10n.reviewHelp,
      submitLabel: l10n.submitButton,
      onSubmit: _declared ? _submit : null,
      children: [
        Card(
          child: Column(
            children: [
              for (final step in RegistrationStep.reviewable) ...[
                if (step != RegistrationStep.reviewable.first) const Divider(),
                _stepTile(l10n, step),
              ],
            ],
          ),
        ),
        CheckboxListTile(
          value: _declared,
          onChanged: (value) => setState(() => _declared = value!),
          title: Text(l10n.declaration),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
      ],
    );
  }

  Widget _stepTile(AppLocalizations l10n, RegistrationStep step) {
    final skipped =
        step == RegistrationStep.tds && widget.registration.tdsSkipped;
    final done = widget.registration.completedSteps.contains(step) && !skipped;
    return ListTile(
      contentPadding: const EdgeInsets.only(
        left: AppSpacing.s4,
        right: AppSpacing.s2,
      ),
      leading: Icon(
        done ? Icons.check_circle : Icons.remove_circle_outline,
        color: done ? AppColors.success : context.look.muted,
      ),
      title: Text(stepLabel(l10n, step)),
      subtitle: skipped ? Text(l10n.skipped) : null,
      trailing: TextButton(
        onPressed: () => widget.onEdit(step),
        child: Text(l10n.editButton),
      ),
    );
  }
}
