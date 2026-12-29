import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/localization/locale_controller.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/weave.dart';
import '../../../l10n/app_localizations.dart';
import '../domain/registration.dart';

/// Woven field with Back (or the brand) and the language switch, plus
/// "Step x of 10" when in a step. The body is usually a SheetPage.
class RegistrationScaffold extends ConsumerWidget {
  const RegistrationScaffold({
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
    final headerButton = TextButton.styleFrom(foregroundColor: Colors.white);
    return WovenField(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          backgroundColor: Colors.transparent,
          scrolledUnderElevation: 0,
          systemOverlayStyle: SystemUiOverlayStyle.light,
          automaticallyImplyLeading: false,
          titleSpacing: onBack == null ? AppSpacing.s5 : AppSpacing.s3,
          title: onBack == null
              ? const BrandName()
              : TextButton.icon(
                  style: headerButton,
                  onPressed: onBack,
                  icon: const Icon(Icons.arrow_back),
                  label: Text(l10n.backButton),
                ),
          actions: [
            Tooltip(
              message: l10n.changeLanguage,
              child: TextButton.icon(
                style: headerButton,
                icon: const Icon(Icons.language),
                label: Text(isNepali ? 'English' : 'नेपाली'),
                onPressed: () => ref
                    .read(localeProvider.notifier)
                    .choose(isNepali ? 'en' : 'ne'),
              ),
            ),
            const SizedBox(width: AppSpacing.s3),
          ],
          bottom: stepNumber == null
              ? null
              : PreferredSize(
                  preferredSize: const Size.fromHeight(60),
                  child: _StepProgress(stepNumber!),
                ),
        ),
        body: SafeArea(bottom: false, child: body),
      ),
    );
  }
}

/// "Step x of 10" above one diamond per step on a copper thread.
class _StepProgress extends StatelessWidget {
  const _StepProgress(this.stepNumber);
  final int stepNumber;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return SizedBox(
      height: 60,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.s5),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Scales down so large system fonts still fit the header.
            Flexible(
              child: FittedBox(
                child: Text(
                  l10n.stepProgress(stepNumber, RegistrationStep.total),
                  style: Theme.of(
                    context,
                  ).textTheme.titleMedium?.copyWith(color: context.look.copper),
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.s1),
            SizedBox(
              height: AppSpacing.s5,
              width: double.infinity,
              child: CustomPaint(
                painter: _ThreadPainter(stepNumber, context.look),
              ),
            ),
            const SizedBox(height: AppSpacing.s2),
          ],
        ),
      ),
    );
  }
}

class _ThreadPainter extends CustomPainter {
  const _ThreadPainter(this.current, this.look);
  final int current;
  final Look look;

  static const _radius = 5.0;
  static const _currentRadius = 10.0;

  @override
  void paint(Canvas canvas, Size size) {
    const total = RegistrationStep.total;
    final faint = Colors.white.withValues(alpha: 0.35);
    final y = size.height / 2;
    double x(int step) =>
        _currentRadius +
        (size.width - 2 * _currentRadius) * (step - 1) / (total - 1);
    Path diamond(double x, double radius) => look.bullet(Offset(x, y), radius);

    for (var step = 1; step < total; step++) {
      // The thread stops at each diamond's edge, so outlines stay hollow.
      final start = x(step) + (step == current ? _currentRadius : _radius);
      final end =
          x(step + 1) - (step + 1 == current ? _currentRadius : _radius);
      canvas.drawLine(
        Offset(start, y),
        Offset(math.max(start, end), y),
        Paint()
          ..strokeWidth = 2
          ..color = step < current ? look.copper : faint,
      );
    }
    final fill = Paint()..color = look.copper;
    for (var step = 1; step <= total; step++) {
      if (step == current) {
        canvas
          ..drawPath(diamond(x(step), _currentRadius), fill)
          ..drawPath(diamond(x(step), 4), Paint()..color = Colors.white);
      } else if (step < current) {
        canvas.drawPath(diamond(x(step), _radius), fill);
      } else {
        canvas.drawPath(
          diamond(x(step), _radius),
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1.5
            ..color = faint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_ThreadPainter old) =>
      old.current != current || old.look != look;
}
