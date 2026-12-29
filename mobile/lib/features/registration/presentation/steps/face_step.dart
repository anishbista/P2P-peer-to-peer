import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/look.dart';
import '../../../../core/theme/tokens.dart';
import '../../../../core/widgets/notice.dart';
import '../../../../core/widgets/sheet_page.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../error_text.dart';
import '../labels.dart';

/// Lists the phone's cameras; replaced in tests.
final cameraListProvider = Provider<Future<List<CameraDescription>> Function()>(
  (ref) => availableCameras,
);

enum _Phase { ready, look, blink, turn, checking }

/// Opens the front camera, shows timed prompts, then uploads one selfie.
/// The prompts are not checked: liveness is mocked on the server for now.
class FaceStep extends ConsumerStatefulWidget {
  const FaceStep({super.key, this.onKeep});

  /// Moves on with the scan that already passed. Null when there is none.
  final VoidCallback? onKeep;

  @override
  ConsumerState<FaceStep> createState() => _FaceStepState();
}

class _FaceStepState extends ConsumerState<FaceStep> {
  static const _promptTime = Duration(seconds: 3);

  CameraController? _camera;
  _Phase _phase = _Phase.ready;
  String? _error;

  @override
  void dispose() {
    _camera?.dispose();
    super.dispose();
  }

  Future<void> _scan() async {
    final l10n = AppLocalizations.of(context);
    setState(() => _error = null);
    try {
      final selfie = await _takeSelfie();
      if (selfie == null || !mounted) return;
      await ref
          .read(registrationProvider.notifier)
          .save((repository) => repository.verifyFace(selfie));
    } on CameraException {
      _error = l10n.faceCameraError;
    } catch (error) {
      _error = errorText(l10n, error);
    }
    await _closeCamera();
  }

  /// Returns null if the user left the screen during the scan.
  Future<String?> _takeSelfie() async {
    final cameras = await ref.read(cameraListProvider)();
    if (!mounted) return null;
    final front = cameras
        .where((camera) => camera.lensDirection == CameraLensDirection.front)
        .firstOrNull;
    if (front == null) throw CameraException('noFrontCamera', null);

    final camera = CameraController(
      front,
      ResolutionPreset.high,
      enableAudio: false,
    );
    _camera = camera;
    await camera.initialize();
    for (final phase in [_Phase.look, _Phase.blink, _Phase.turn]) {
      if (!mounted) return null;
      setState(() => _phase = phase);
      await Future<void>.delayed(_promptTime);
    }
    if (!mounted) return null;
    setState(() => _phase = _Phase.look);
    await Future<void>.delayed(_promptTime);
    if (!mounted) return null;
    final photo = await camera.takePicture();
    if (!mounted) return null;
    setState(() => _phase = _Phase.checking);
    return photo.path;
  }

  Future<void> _closeCamera() async {
    if (!mounted) return;
    final camera = _camera;
    setState(() {
      _camera = null;
      _phase = _Phase.ready;
    });
    await camera?.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final camera = _camera;
    final prompt = switch (_phase) {
      _Phase.ready => l10n.faceHelp,
      _Phase.look => l10n.faceLook,
      _Phase.blink => l10n.faceBlink,
      _Phase.turn => l10n.faceTurn,
      _Phase.checking => l10n.faceChecking,
    };
    return SheetPage(
      hero: PageHeading(
        icon: stepIcon(RegistrationStep.face),
        title: l10n.stepFace,
        help: widget.onKeep == null ? null : l10n.faceAlreadyVerified,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Center(
            child: Container(
              width: 240,
              height: 320,
              clipBehavior: Clip.antiAlias,
              decoration: ShapeDecoration(
                color: context.look.primarySoft,
                shape: OvalBorder(),
              ),
              foregroundDecoration: ShapeDecoration(
                shape: OvalBorder(
                  side: BorderSide(color: context.look.copperDeep, width: 4),
                ),
              ),
              child: camera != null && _phase != _Phase.ready
                  ? FittedBox(
                      fit: BoxFit.cover,
                      child: SizedBox(width: 240, child: CameraPreview(camera)),
                    )
                  : Icon(
                      Icons.face_outlined,
                      size: 96,
                      color: context.look.primary,
                    ),
            ),
          ),
          const SizedBox(height: AppSpacing.s4),
          Text(prompt, style: text.titleLarge, textAlign: TextAlign.center),
          const SizedBox(height: AppSpacing.s4),
          if (_error != null) Notice.error(_error!),
          const SizedBox(height: AppSpacing.s2),
          if (_phase == _Phase.ready) ...[
            FilledButton(
              onPressed: camera == null ? _scan : null,
              child: Text(_error == null ? l10n.faceStart : l10n.retryButton),
            ),
            if (widget.onKeep != null)
              TextButton(
                onPressed: camera == null ? widget.onKeep : null,
                child: Text(l10n.faceKeep),
              ),
          ],
        ],
      ),
    );
  }
}
