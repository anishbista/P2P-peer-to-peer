import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/app_localizations.dart';
import '../platform/platform_settings.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';

/// Puts the "Demo" line above every screen, dialogs included.
class DemoStrip extends ConsumerStatefulWidget {
  const DemoStrip({super.key, required this.child});
  final Widget child;

  @override
  ConsumerState<DemoStrip> createState() => _DemoStripState();
}

class _DemoStripState extends ConsumerState<DemoStrip> {
  late final AppLifecycleListener _lifecycle;

  @override
  void initState() {
    super.initState();
    // An admin may have switched the scenario while the app was closed.
    _lifecycle = AppLifecycleListener(
      onResume: () => ref.invalidate(platformSettingsProvider),
    );
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final capLifted =
        ref.watch(platformSettingsProvider).value?.isCapLifted ?? false;
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light,
      child: Column(
        children: [
          Material(
            color: context.look.night,
            child: SafeArea(
              bottom: false,
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: AppSpacing.s4,
                  vertical: AppSpacing.s1,
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Transform.rotate(
                      angle: math.pi / 4,
                      child: SizedBox.square(
                        dimension: 6,
                        child: ColoredBox(color: context.look.copper),
                      ),
                    ),
                    const SizedBox(width: AppSpacing.s2),
                    Flexible(
                      child: Text(
                        capLifted
                            ? '${l10n.demoLabel} · ${l10n.scenarioCapLifted}'
                            : l10n.demoLabel,
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: context.look.copper,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          Expanded(
            child: MediaQuery.removePadding(
              context: context,
              removeTop: true,
              child: widget.child,
            ),
          ),
        ],
      ),
    );
  }
}
