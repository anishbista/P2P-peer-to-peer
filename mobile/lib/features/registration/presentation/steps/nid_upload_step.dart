import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/widgets/notice.dart';
import '../../../../core/widgets/photo_field.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class NidUploadStep extends ConsumerStatefulWidget {
  const NidUploadStep({super.key, this.onKeep});

  /// Moves on with the photo that is already saved. Null when there is none.
  final VoidCallback? onKeep;

  @override
  ConsumerState<NidUploadStep> createState() => _NidUploadStepState();
}

class _NidUploadStepState extends ConsumerState<NidUploadStep> {
  String? _front;

  Future<void> _continue() async {
    final front = _front;
    if (front == null) return widget.onKeep!();
    await ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.uploadNid(front));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final saved = widget.onKeep != null;
    return StepForm(
      icon: stepIcon(RegistrationStep.nidUpload),
      title: l10n.stepNidUpload,
      help: saved ? l10n.nidPhotoSaved : l10n.nidUploadHelp,
      submitLabel: l10n.continueButton,
      onSubmit: _front != null || saved ? _continue : null,
      children: [
        PhotoField(
          label: l10n.nidFront,
          hint: l10n.photoHint,
          path: _front,
          onPicked: (path) => setState(() => _front = path),
        ),
        Notice(l10n.photoPrivacy),
      ],
    );
  }
}
