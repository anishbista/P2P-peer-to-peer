import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/device/biometric_auth.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/code_field.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/data/registration_controller.dart';
import '../../registration/data/registration_repository.dart';
import '../../registration/presentation/entry_scaffold.dart';
import '../../registration/presentation/step_form.dart';
import '../data/app_lock.dart';

enum _View { login, forgot, reset }

/// Password or fingerprint login, and resetting a forgotten password.
///
/// With [savedPhone] it opens the account already on this phone. Without it,
/// the user types their number and can go back to SMS sign-in.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({
    super.key,
    this.savedPhone,
    this.fingerprint = false,
    this.onUseCode,
  });

  final String? savedPhone;
  final bool fingerprint;
  final VoidCallback? onUseCode;

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _code = TextEditingController();
  final _newPassword = TextEditingController();
  final _confirm = TextEditingController();
  _View _view = _View.login;
  bool _fingerprintFailed = false;

  RegistrationController get _controller =>
      ref.read(registrationProvider.notifier);
  String get _number => widget.savedPhone ?? '+977${_phone.text}';

  @override
  void dispose() {
    for (final controller in [
      _phone,
      _password,
      _code,
      _newPassword,
      _confirm,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _unlock() => ref.read(appLockProvider.notifier).unlock();

  Future<void> _login() async {
    await _controller.login(_number, _password.text);
    if (mounted) _unlock();
  }

  Future<void> _useFingerprint() async {
    final reason = AppLocalizations.of(context).biometricReason;
    setState(() => _fingerprintFailed = false);
    final ok = await ref.read(biometricAuthProvider).authenticate(reason);
    if (!mounted) return;
    ok ? _unlock() : setState(() => _fingerprintFailed = true);
  }

  Future<void> _sendCode() async {
    await ref.read(registrationRepositoryProvider).forgotPassword(_number);
    if (mounted) setState(() => _view = _View.reset);
  }

  Future<void> _reset() async {
    await _controller.resetPassword(_number, _code.text, _newPassword.text);
    if (mounted) _unlock();
  }

  /// Removes the saved account from this phone.
  Future<void> _forgetAccount() async {
    await ref.read(appLockProvider.notifier).forget();
  }

  void _show(_View view) => setState(() => _view = view);

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final back = switch (_view) {
      _View.login => widget.onUseCode,
      _View.forgot => () => _show(_View.login),
      _View.reset => () => _show(_View.forgot),
    };
    return PopScope(
      canPop: back == null,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) back?.call();
      },
      child: EntryScaffold(
        onBack: back,
        body: switch (_view) {
          _View.login => _loginForm(l10n),
          _View.forgot => _forgotForm(l10n),
          _View.reset => _resetForm(l10n),
        },
      ),
    );
  }

  Widget _loginForm(AppLocalizations l10n) {
    final saved = widget.savedPhone;
    return StepForm(
      key: const ValueKey(_View.login),
      isEntry: true,
      title: l10n.loginTitle,
      help: saved == null ? l10n.loginHelp : l10n.loginSavedHelp(saved),
      submitLabel: l10n.loginButton,
      onSubmit: _login,
      secondaryLabel: saved == null ? l10n.registerLink : l10n.useAnotherNumber,
      onSecondary: saved == null
          ? () async => widget.onUseCode?.call()
          : _forgetAccount,
      children: [
        if (widget.fingerprint) ...[
          OutlinedButton.icon(
            onPressed: _useFingerprint,
            icon: const Icon(Icons.fingerprint),
            label: Text(l10n.loginFingerprint),
          ),
          if (_fingerprintFailed)
            Padding(
              padding: const EdgeInsets.only(top: AppSpacing.s3),
              child: Notice.error(l10n.biometricFailed),
            ),
          const SizedBox(height: AppSpacing.s5),
        ],
        if (saved == null) PhoneField(controller: _phone),
        PasswordField(controller: _password, label: l10n.password),
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton(
            onPressed: () => _show(_View.forgot),
            child: Text(l10n.forgotPassword),
          ),
        ),
      ],
    );
  }

  Widget _forgotForm(AppLocalizations l10n) => StepForm(
    key: const ValueKey(_View.forgot),
    isEntry: true,
    icon: Icons.lock_reset,
    title: l10n.forgotTitle,
    help: l10n.forgotHelp,
    submitLabel: l10n.sendCode,
    onSubmit: _sendCode,
    children: [
      if (widget.savedPhone case final saved?)
        Text(
          saved,
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.titleMedium,
        )
      else
        PhoneField(controller: _phone),
      const SizedBox(height: AppSpacing.s4),
    ],
  );

  Widget _resetForm(AppLocalizations l10n) => StepForm(
    key: const ValueKey(_View.reset),
    isEntry: true,
    icon: Icons.lock_reset,
    title: l10n.forgotTitle,
    help: l10n.forgotCodeHelp(_number),
    submitLabel: l10n.resetButton,
    onSubmit: _reset,
    children: [
      CodeField(controller: _code),
      PasswordField(
        controller: _newPassword,
        label: l10n.newPassword,
        isNew: true,
      ),
      PasswordField(
        controller: _confirm,
        label: l10n.confirmPassword,
        mustMatch: _newPassword,
      ),
    ],
  );
}
