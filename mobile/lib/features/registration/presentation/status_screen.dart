import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../data/registration_controller.dart';
import '../domain/registration.dart';
import 'error_text.dart';
import 'registration_scaffold.dart';

/// Shown once registration is submitted, until an admin approves it.
class StatusScreen extends ConsumerStatefulWidget {
  const StatusScreen({super.key, required this.registration});
  final Registration registration;

  @override
  ConsumerState<StatusScreen> createState() => _StatusScreenState();
}

class _StatusScreenState extends ConsumerState<StatusScreen> {
  bool _busy = false;

  Future<void> _run(Future<void> Function() action) async {
    final messenger = ScaffoldMessenger.of(context);
    final l10n = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      await action();
    } catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(errorText(l10n, error))));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final registration = widget.registration;
    final controller = ref.read(registrationProvider.notifier);
    final l10n = AppLocalizations.of(context);
    final rejected = registration.status == RegistrationStatus.rejected;
    return RegistrationScaffold(
      body: SheetPage(
        hero: PageHeading(
          icon: rejected ? Icons.edit_note : Icons.hourglass_top,
          title: rejected
              ? l10n.statusRejectedTitle
              : l10n.statusSubmittedTitle,
          help: rejected ? null : l10n.statusSubmittedBody,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (rejected)
              Notice.error(l10n.rejectionReason(registration.rejectionReason))
            else
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(AppSpacing.s5),
                  child: Column(
                    children: [
                      _TimelineRow(l10n.timelineSent, _Stage.done),
                      _TimelineRow(l10n.timelineReview, _Stage.now),
                      _TimelineRow(l10n.timelineOpen, _Stage.next),
                    ],
                  ),
                ),
              ),
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(
                      rejected
                          ? () => controller.save(
                              (repository) => repository.reopen(),
                            )
                          : controller.refresh,
                    ),
              child: Text(rejected ? l10n.fixDetails : l10n.checkStatus),
            ),
            const SizedBox(height: AppSpacing.s2),
            TextButton(
              onPressed: controller.signOut,
              child: Text(l10n.signOut),
            ),
          ],
        ),
      ),
    );
  }
}

enum _Stage { done, now, next }

/// One stage on the vertical thread: what happened, is happening, comes next.
class _TimelineRow extends StatelessWidget {
  const _TimelineRow(this.label, this.stage);
  final String label;
  final _Stage stage;

  @override
  Widget build(BuildContext context) {
    final last = stage == _Stage.next;
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: AppSpacing.s5,
            child: CustomPaint(painter: _StagePainter(stage)),
          ),
          const SizedBox(width: AppSpacing.s4),
          Expanded(
            child: Padding(
              padding: EdgeInsets.only(bottom: last ? 0 : AppSpacing.s5),
              child: Text(
                label,
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  color: last ? AppColors.muted : null,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _StagePainter extends CustomPainter {
  const _StagePainter(this.stage);
  final _Stage stage;

  @override
  void paint(Canvas canvas, Size size) {
    const centre = Offset(12, 12);
    final color = stage == _Stage.next
        ? AppColors.borderStrong
        : AppColors.copperDeep;
    final radius = stage == _Stage.now ? 11.0 : 7.0;
    Path diamond(double r) => Path()
      ..addPolygon([
        centre.translate(0, -r),
        centre.translate(r, 0),
        centre.translate(0, r),
        centre.translate(-r, 0),
      ], true);
    if (stage != _Stage.next) {
      canvas.drawLine(
        centre.translate(0, radius),
        Offset(centre.dx, size.height),
        Paint()
          ..strokeWidth = 2
          ..color = stage == _Stage.done
              ? AppColors.copperDeep
              : AppColors.border,
      );
    }
    canvas.drawPath(
      diamond(radius),
      Paint()
        ..color = color
        ..strokeWidth = 2
        ..style = stage == _Stage.next
            ? PaintingStyle.stroke
            : PaintingStyle.fill,
    );
    if (stage == _Stage.now) {
      canvas.drawPath(diamond(4), Paint()..color = AppColors.surface);
    }
  }

  @override
  bool shouldRepaint(_StagePainter old) => old.stage != stage;
}
