import 'package:flutter/material.dart';

import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/weave.dart';
import '../../../l10n/app_localizations.dart';

/// Copper card (navy in the blue look) that shows an approved user's name and mobile number.
class AccountCard extends StatelessWidget {
  const AccountCard({super.key, required this.name, required this.phone});

  final String name;
  final String phone;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final look = context.look;
    final ink = look.isWoven ? look.night : Colors.white;
    final strong = text.titleMedium?.copyWith(color: ink);
    return Container(
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(AppRadius.card),
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: look.isWoven
              ? [const Color(0xFFF2BC92), look.copper]
              : [look.night, look.cardHigh],
        ),
      ),
      child: CustomPaint(
        painter: !look.isWoven
            ? const LightPainter(1)
            : WeavePainter(
                thread: Colors.white.withValues(alpha: 0.2),
                centre: ink.withValues(alpha: 0.2),
              ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.all(AppSpacing.s5),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      Icon(Icons.verified_user, color: strong?.color),
                      const SizedBox(width: AppSpacing.s2),
                      Expanded(child: Text(l10n.homeVerified, style: strong)),
                      BrandMark(height: 28, color: ink, first: Colors.white),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.s6),
                  Text(name, style: text.headlineSmall?.copyWith(color: ink)),
                  Text(phone, style: strong?.copyWith(letterSpacing: 1)),
                ],
              ),
            ),
            WeaveBand(color: look.isWoven ? ink : look.copper),
          ],
        ),
      ),
    );
  }
}
