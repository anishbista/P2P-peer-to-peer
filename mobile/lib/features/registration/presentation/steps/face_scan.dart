import 'dart:math' as math;

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/tokens.dart';
import '../../../../l10n/app_localizations.dart';

/// Lists the phone's cameras; replaced in tests.
final cameraListProvider = Provider<Future<List<CameraDescription>> Function()>(
  (ref) => availableCameras,
);

/// What the user does during the scan, in this order. The photo is taken at
/// the end of the last one.
enum FaceAction { look, blink, turn, hold }

/// Opens the front camera on a dark page, shows the actions one after the
/// other, and closes with the path of one photo. Null: the user stopped it.
/// Closes with a [CameraException] when the camera does not open.
///
/// The actions are not checked: liveness is mocked on the server for now. A
/// tick only means that its time is over.
class FaceScanPage extends ConsumerStatefulWidget {
  const FaceScanPage({super.key});

  @override
  ConsumerState<FaceScanPage> createState() => _FaceScanPageState();
}

class _FaceScanPageState extends ConsumerState<FaceScanPage> {
  static const _time = Duration(seconds: 3);

  CameraController? _camera;
  FaceAction _action = FaceAction.look;

  @override
  void initState() {
    super.initState();
    _scan();
  }

  @override
  void dispose() {
    _camera?.dispose();
    super.dispose();
  }

  Future<void> _scan() async {
    Object? result;
    try {
      result = await _takePhoto();
    } on CameraException catch (error) {
      result = error;
    }
    if (mounted) Navigator.of(context).pop(result);
  }

  /// Returns null if the user left the page during the scan.
  Future<String?> _takePhoto() async {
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
    for (final action in FaceAction.values) {
      if (!mounted) return null;
      setState(() => _action = action);
      await Future<void>.delayed(_time);
    }
    if (!mounted) return null;
    return (await camera.takePicture()).path;
  }

  @override
  Widget build(BuildContext context) {
    final camera = _camera;
    return FaceScanView(
      action: _action,
      onClose: () => Navigator.of(context).pop(),
      preview: camera != null && camera.value.isInitialized
          ? FittedBox(
              fit: BoxFit.cover,
              child: SizedBox(width: 240, child: CameraPreview(camera)),
            )
          : null,
    );
  }
}

/// The page itself, without the camera. Dark in both looks, so that the light
/// of the screen does not change the photo much.
class FaceScanView extends StatefulWidget {
  const FaceScanView({
    super.key,
    required this.action,
    required this.onClose,
    this.preview,
  });

  final FaceAction action;
  final VoidCallback onClose;

  /// Null until the camera is ready.
  final Widget? preview;

  @override
  State<FaceScanView> createState() => _FaceScanViewState();
}

/// Success on a dark page: the usual green is too dark there.
const _light = Color(0xFF3DBE78);

class _FaceScanViewState extends State<FaceScanView>
    with SingleTickerProviderStateMixin {
  late final _move = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2200),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    MediaQuery.disableAnimationsOf(context) ? _move.stop() : _move.repeat();
  }

  @override
  void dispose() {
    _move.dispose();
    super.dispose();
  }

  String _name(AppLocalizations l10n, FaceAction action) => switch (action) {
    FaceAction.look => l10n.faceLook,
    FaceAction.blink => l10n.faceBlink,
    FaceAction.turn => l10n.faceTurn,
    FaceAction.hold => l10n.faceHold,
  };

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final soft = Colors.white.withValues(alpha: 0.7);
    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        top: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Column(
            children: [
              Row(
                children: [
                  IconButton(
                    tooltip: l10n.closeScan,
                    onPressed: widget.onClose,
                    icon: const Icon(Icons.close),
                    style: IconButton.styleFrom(
                      foregroundColor: Colors.white,
                      backgroundColor: Colors.white.withValues(alpha: 0.12),
                    ),
                  ),
                  Expanded(child: Center(child: _pill(l10n, text))),
                  const SizedBox(width: 48),
                ],
              ),
              const SizedBox(height: AppSpacing.s4),
              // Read aloud each time it changes.
              Semantics(
                liveRegion: true,
                child: AnimatedSwitcher(
                  duration: const Duration(milliseconds: 250),
                  child: Text(
                    _name(l10n, widget.action),
                    key: ValueKey(widget.action),
                    textAlign: TextAlign.center,
                    style: text.headlineSmall?.copyWith(color: Colors.white),
                  ),
                ),
              ),
              const SizedBox(height: AppSpacing.s1),
              Text(
                l10n.faceInside,
                textAlign: TextAlign.center,
                style: text.bodySmall?.copyWith(color: soft),
              ),
              const SizedBox(height: AppSpacing.s5),
              _oval(),
              const SizedBox(height: AppSpacing.s5),
              _guide(),
              const SizedBox(height: AppSpacing.s4),
              _list(l10n, text, soft),
            ],
          ),
        ),
      ),
    );
  }

  Widget _pill(AppLocalizations l10n, TextTheme text) => Container(
    padding: const EdgeInsets.symmetric(
      horizontal: AppSpacing.s3,
      vertical: AppSpacing.s1,
    ),
    decoration: BoxDecoration(
      color: Colors.white.withValues(alpha: 0.12),
      borderRadius: BorderRadius.circular(AppRadius.button),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.circle, size: 10, color: Color(0xFFE5484D)),
        const SizedBox(width: AppSpacing.s2),
        Flexible(
          child: Text(
            l10n.faceTitle,
            style: text.bodySmall?.copyWith(color: Colors.white),
          ),
        ),
      ],
    ),
  );

  Widget _oval() => Container(
    width: 220,
    height: 280,
    decoration: ShapeDecoration(
      color: const Color(0xFF17191C),
      shape: const OvalBorder(side: BorderSide(color: _light, width: 3)),
      shadows: [
        BoxShadow(color: _light.withValues(alpha: 0.35), blurRadius: 24),
      ],
    ),
    child: ClipOval(
      child: Stack(
        fit: StackFit.expand,
        children: [
          widget.preview ??
              Icon(
                Icons.face_outlined,
                size: 88,
                color: Colors.white.withValues(alpha: 0.4),
              ),
          AnimatedBuilder(
            animation: _move,
            // Down and up again.
            builder: (_, _) => Align(
              alignment: Alignment(0, -math.cos(_move.value * 2 * math.pi)),
              child: Container(
                height: 2,
                decoration: BoxDecoration(
                  color: _light,
                  boxShadow: [
                    BoxShadow(
                      color: _light.withValues(alpha: 0.6),
                      blurRadius: 12,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    ),
  );

  /// A small face that does what the user should do.
  Widget _guide() => ExcludeSemantics(
    child: AnimatedBuilder(
      animation: _move,
      builder: (_, _) => CustomPaint(
        size: const Size.square(72),
        painter: _GuidePainter(widget.action, _move.value),
      ),
    ),
  );

  Widget _list(AppLocalizations l10n, TextTheme text, Color soft) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(AppSpacing.s4),
    decoration: BoxDecoration(
      color: Colors.white.withValues(alpha: 0.08),
      borderRadius: BorderRadius.circular(AppRadius.card),
      border: Border.all(color: Colors.white.withValues(alpha: 0.12)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(l10n.faceSteps, style: text.bodySmall?.copyWith(color: soft)),
        for (final action in FaceAction.values)
          Padding(
            padding: const EdgeInsets.only(top: AppSpacing.s2),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    '${action.index + 1}. ${_name(l10n, action)}',
                    style: text.bodyLarge?.copyWith(
                      color: action.index > widget.action.index
                          ? soft
                          : Colors.white,
                      fontWeight: action == widget.action
                          ? FontWeight.w600
                          : null,
                    ),
                  ),
                ),
                if (action.index < widget.action.index)
                  const Icon(Icons.check, size: 20, color: _light),
              ],
            ),
          ),
      ],
    ),
  );
}

class _GuidePainter extends CustomPainter {
  const _GuidePainter(this.action, this.t);
  final FaceAction action;

  /// From 0 to 1, again and again.
  final double t;

  @override
  void paint(Canvas canvas, Size size) {
    final centre = size.center(Offset.zero);
    final line = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeCap = StrokeCap.round;
    canvas
      ..drawCircle(centre, 35, line..color = Colors.white54)
      ..drawOval(
        Rect.fromCenter(center: centre, width: 38, height: 48),
        line..color = Colors.white,
      );
    // Turning the head moves the eyes and the mouth to one side.
    final side = action == FaceAction.turn
        ? 8 * math.sin(t * 2 * math.pi)
        : 0.0;
    final isClosed = action == FaceAction.blink && ((t * 4) % 2) > 1.4;
    for (final eye in [-7.0, 7.0]) {
      final place = centre.translate(eye + side, -5);
      isClosed
          ? canvas.drawLine(place.translate(-3, 0), place.translate(3, 0), line)
          : canvas.drawCircle(place, 2.5, Paint()..color = Colors.white);
    }
    canvas.drawArc(
      Rect.fromCenter(center: centre.translate(side, 6), width: 16, height: 10),
      0.3,
      math.pi - 0.6,
      false,
      line,
    );
  }

  @override
  bool shouldRepaint(_GuidePainter old) => old.t != t || old.action != action;
}
