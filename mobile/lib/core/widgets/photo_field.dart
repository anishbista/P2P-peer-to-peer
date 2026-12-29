import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/app_localizations.dart';
import '../device/photo_picker.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';
import 'notice.dart';

/// Document photo taken with the camera or chosen from the gallery.
class PhotoField extends ConsumerWidget {
  const PhotoField({
    super.key,
    required this.label,
    this.hint,
    required this.path,
    required this.onPicked,
  });

  final String label;

  /// Advice shown until a photo is added.
  final String? hint;
  final String? path;
  final ValueChanged<String> onPicked;

  Future<void> _pick(
    BuildContext context,
    WidgetRef ref, {
    required bool fromCamera,
  }) async {
    final messenger = ScaffoldMessenger.of(context);
    final message = AppLocalizations.of(context).errorPhotoAccess;
    try {
      final picked = await ref
          .read(photoPickerProvider)
          .pick(fromCamera: fromCamera);
      if (picked != null && context.mounted) onPicked(picked);
    } on PlatformException {
      messenger.showSnackBar(SnackBar(content: Text(message)));
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(label, style: text.titleLarge),
            const SizedBox(height: AppSpacing.s3),
            CustomPaint(
              foregroundPainter: _FrameCorners(context.look.copperDeep),
              child: Container(
                height: 200,
                decoration: BoxDecoration(
                  color: context.look.primarySoft,
                  borderRadius: BorderRadius.circular(AppRadius.notice),
                ),
                clipBehavior: Clip.antiAlias,
                alignment: Alignment.center,
                child: path == null
                    ? _empty(context, text)
                    : Image.file(
                        File(path!),
                        fit: BoxFit.contain,
                        errorBuilder: (_, _, _) => const Icon(Icons.image),
                      ),
              ),
            ),
            const SizedBox(height: AppSpacing.s3),
            if (path != null)
              Notice(
                l10n.photoAdded,
                icon: Icons.check_circle,
                color: AppColors.success,
                soft: AppColors.successSoft,
              ),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _pick(context, ref, fromCamera: true),
                    icon: const Icon(Icons.photo_camera_outlined),
                    label: Text(l10n.takePhoto),
                  ),
                ),
                const SizedBox(width: AppSpacing.s3),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: () => _pick(context, ref, fromCamera: false),
                    icon: const Icon(Icons.photo_library_outlined),
                    label: Text(l10n.chooseFromGallery),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _empty(BuildContext context, TextTheme text) => Padding(
    padding: const EdgeInsets.all(AppSpacing.s5),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.add_a_photo_outlined, size: 40, color: context.look.link),
        if (hint != null) ...[
          const SizedBox(height: AppSpacing.s2),
          Flexible(
            child: Text(
              hint!,
              textAlign: TextAlign.center,
              style: text.bodySmall,
              overflow: TextOverflow.fade,
            ),
          ),
        ],
      ],
    ),
  );
}

/// Viewfinder corners, to show where the whole document should fit.
class _FrameCorners extends CustomPainter {
  const _FrameCorners(this.color);
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    const inset = AppSpacing.s3;
    const arm = AppSpacing.s5;
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;
    for (final (x, dx) in [(inset, arm), (size.width - inset, -arm)]) {
      for (final (y, dy) in [(inset, arm), (size.height - inset, -arm)]) {
        canvas.drawPath(
          Path()
            ..moveTo(x + dx, y)
            ..lineTo(x, y)
            ..lineTo(x, y + dy),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_FrameCorners old) => old.color != color;
}
