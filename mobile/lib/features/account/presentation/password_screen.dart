import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/widgets/form_fields.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/data/registration_controller.dart';
import '../../registration/presentation/registration_scaffold.dart';
import '../../registration/presentation/step_form.dart';

/// Creates the first password after approval, or changes it from home.
class PasswordScreen extends ConsumerStatefulWidget {
  const PasswordScreen({super.key, this.onDone});

  /// Set when changing a password: called after saving or going back.
  final VoidCallback? onDone;

  @override
  ConsumerState<PasswordScreen> createState() => _PasswordScreenState();
}

class _PasswordScreenState extends ConsumerState<PasswordScreen> {
  final _current = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();

  bool get _changing => widget.onDone != null;

  @override
  void dispose() {
    _current.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final messenger = ScaffoldMessenger.of(context);
    final message = AppLocalizations.of(context).passwordSaved;
    await ref
        .read(registrationProvider.notifier)
        .setPassword(_password.text, current: _current.text);
    messenger.showSnackBar(SnackBar(content: Text(message)));
    widget.onDone?.call();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RegistrationScaffold(
      onBack: widget.onDone,
      body: StepForm(
        icon: Icons.lock_outline,
        title: _changing ? l10n.changePasswordTitle : l10n.createPasswordTitle,
        help: _changing ? null : l10n.createPasswordHelp,
        submitLabel: l10n.savePassword,
        onSubmit: _save,
        children: [
          if (_changing)
            PasswordField(controller: _current, label: l10n.currentPassword),
          PasswordField(
            controller: _password,
            label: l10n.newPassword,
            isNew: true,
          ),
          PasswordField(
            controller: _confirm,
            label: l10n.confirmPassword,
            mustMatch: _password,
          ),
        ],
      ),
    );
  }
}
