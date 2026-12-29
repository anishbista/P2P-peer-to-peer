import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/tokens.dart';
import '../../../../core/widgets/icon_badge.dart';
import '../../../../core/widgets/notice.dart';
import '../../../../core/widgets/sheet_page.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../error_text.dart';
import '../labels.dart';
import 'face_scan.dart';

/// Explains the scan, opens it, and sends the photo.
class FaceStep extends ConsumerStatefulWidget {
  const FaceStep({super.key, this.onKeep});

  /// Moves on with the scan that already passed. Null when there is none.
  final VoidCallback? onKeep;

  @override
  ConsumerState<FaceStep> createState() => _FaceStepState();
}

class _FaceStepState extends ConsumerState<FaceStep> {
  bool _isChecking = false;
  String? _error;

  Future<void> _scan() async {
    final l10n = AppLocalizations.of(context);
    setState(() => _error = null);
    final result = await Navigator.of(context).push(
      MaterialPageRoute<Object>(
        fullscreenDialog: true,
        builder: (_) => const FaceScanPage(),
      ),
    );
    if (!mounted || result == null) return;
    if (result is CameraException) {
      return setState(() => _error = l10n.faceCameraError);
    }
    setState(() => _isChecking = true);
    try {
      await ref
          .read(registrationProvider.notifier)
          .save((repository) => repository.verifyFace(result as String));
    } catch (error) {
      _error = errorText(l10n, error);
    }
    if (mounted) setState(() => _isChecking = false);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return SheetPage(
      hero: PageHeading(
        icon: stepIcon(RegistrationStep.face),
        title: l10n.stepFace,
        help: widget.onKeep == null ? null : l10n.faceAlreadyVerified,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: AppSpacing.s4),
          const Center(child: IconBadge(Icons.face_outlined, large: true)),
          const SizedBox(height: AppSpacing.s5),
          Text(
            _isChecking ? l10n.faceChecking : l10n.faceHelp,
            style: Theme.of(context).textTheme.titleMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: AppSpacing.s5),
          if (_error != null) Notice.error(_error!),
          if (_isChecking)
            const LinearProgressIndicator()
          else ...[
            FilledButton(
              onPressed: _scan,
              child: Text(_error == null ? l10n.faceStart : l10n.retryButton),
            ),
            if (widget.onKeep != null)
              TextButton(onPressed: widget.onKeep, child: Text(l10n.faceKeep)),
          ],
        ],
      ),
    );
  }
}
