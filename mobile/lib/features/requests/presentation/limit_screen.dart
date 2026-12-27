import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/step_form.dart';
import '../data/requests_repository.dart';
import 'requests_page.dart';

/// Asks for the consent, runs the check and goes back to the home screen,
/// where the card shows the result.
class LimitScreen extends ConsumerStatefulWidget {
  const LimitScreen({super.key});

  @override
  ConsumerState<LimitScreen> createState() => _LimitScreenState();
}

class _LimitScreenState extends ConsumerState<LimitScreen> {
  bool _consent = false;

  Future<void> _check() async {
    await ref.read(requestsActionsProvider).checkMyLimit();
    if (mounted) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: StepForm(
        icon: Icons.speed_outlined,
        title: l10n.myLimitTitle,
        help: l10n.myLimitCheckHelp,
        submitLabel: l10n.myLimitCheck,
        onSubmit: _consent ? _check : null,
        children: [
          CheckboxListTile(
            value: _consent,
            onChanged: (value) => setState(() => _consent = value!),
            title: Text(l10n.myLimitConsent),
            controlAffinity: ListTileControlAffinity.leading,
            contentPadding: EdgeInsets.zero,
          ),
        ],
      ),
    );
  }
}
