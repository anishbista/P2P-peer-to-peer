import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/code_field.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../l10n/app_localizations.dart';
import '../../account/presentation/login_screen.dart';
import '../../figures/presentation/figures_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/registration_controller.dart';
import '../data/registration_repository.dart';
import 'entry_scaffold.dart';
import 'step_form.dart';

/// Steps 1 and 2: mobile number with terms, then the OTP.
class SignInScreen extends ConsumerStatefulWidget {
  const SignInScreen({super.key});

  @override
  ConsumerState<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends ConsumerState<SignInScreen> {
  static const _resendSeconds = 60;

  final _phone = TextEditingController();
  final _code = TextEditingController();
  bool _termsAccepted = false;
  bool _codeSent = false;
  bool _passwordLogin = false;
  int _secondsLeft = 0;
  String? _sentTo;
  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    _phone.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _continueWithPhone() async {
    // Back and forth with the same number: the last code is still valid.
    if (_sentTo == _phone.text && _secondsLeft > 0) {
      setState(() => _codeSent = true);
    } else {
      await _sendCode();
    }
  }

  Future<void> _sendCode() async {
    await ref
        .read(registrationRepositoryProvider)
        .requestOtp(_phone.text, termsAccepted: _termsAccepted);
    if (!mounted) return;
    _code.clear();
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
      setState(() => _secondsLeft--);
      if (_secondsLeft == 0) timer.cancel();
    });
    setState(() {
      _codeSent = true;
      _sentTo = _phone.text;
      _secondsLeft = _resendSeconds;
    });
  }

  void _changeNumber() => setState(() => _codeSent = false);

  void _showTerms() {
    final l10n = AppLocalizations.of(context);
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.termsTitle),
        content: SingleChildScrollView(child: Text(l10n.termsBody)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(l10n.closeButton),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    if (_passwordLogin) {
      return LoginScreen(
        onUseCode: () => setState(() => _passwordLogin = false),
      );
    }
    return PopScope(
      canPop: !_codeSent,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _changeNumber();
      },
      child: EntryScaffold(
        stepNumber: _codeSent ? 2 : 1,
        onBack: _codeSent ? _changeNumber : null,
        body: _codeSent ? _otpForm(l10n) : _phoneForm(l10n),
      ),
    );
  }

  Widget _phoneForm(AppLocalizations l10n) => StepForm(
    key: const ValueKey('phone'),
    isEntry: true,
    title: l10n.phoneTitle,
    help: l10n.signInHelp,
    submitLabel: l10n.continueButton,
    onSubmit: _termsAccepted ? _continueWithPhone : null,
    secondaryLabel: l10n.loginLink,
    onSecondary: () async => setState(() => _passwordLogin = true),
    children: [
      PhoneField(controller: _phone),
      CheckboxListTile(
        value: _termsAccepted,
        onChanged: (value) => setState(() => _termsAccepted = value!),
        title: Text(l10n.termsAgree),
        controlAffinity: ListTileControlAffinity.leading,
        contentPadding: EdgeInsets.zero,
      ),
      _link(Icons.description_outlined, l10n.termsRead, _showTerms),
      _link(Icons.checklist, l10n.readyTitle, _showReady),
      _link(
        Icons.insights,
        l10n.figuresTitle,
        () => openPage(context, const FiguresScreen()),
      ),
    ],
  );

  Widget _link(IconData icon, String label, VoidCallback onTap) => Align(
    alignment: Alignment.centerLeft,
    child: TextButton.icon(
      onPressed: onTap,
      icon: Icon(icon, size: 20),
      label: Text(label),
    ),
  );

  /// What a new user should have at hand before they start.
  void _showReady() {
    final l10n = AppLocalizations.of(context);
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            AppSpacing.s4,
            0,
            AppSpacing.s4,
            AppSpacing.s4,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              FormSection(l10n.readyTitle),
              _ready(Icons.badge_outlined, l10n.stepNidUpload),
              _ready(Icons.pin_outlined, l10n.pan),
              _ready(
                Icons.receipt_long_outlined,
                '${l10n.tdsCertificate} (${l10n.optional})',
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _ready(IconData icon, String label) =>
      ListTile(leading: Icon(icon), title: Text(label));

  Widget _otpForm(AppLocalizations l10n) => StepForm(
    key: const ValueKey('otp'),
    isEntry: true,
    icon: Icons.phone_iphone,
    title: l10n.otpTitle,
    help: l10n.otpHelp('+977 ${_phone.text}'),
    submitLabel: l10n.continueButton,
    onSubmit: () => ref
        .read(registrationProvider.notifier)
        .verifyOtp(_phone.text, _code.text),
    secondaryLabel: _secondsLeft > 0
        ? l10n.otpResendIn(_secondsLeft)
        : l10n.otpResend,
    onSecondary: _secondsLeft > 0 ? null : _sendCode,
    secondaryIcon: Icons.timer_outlined,
    isSecondaryInside: true,
    children: [
      Center(
        child: TextButton.icon(
          onPressed: _changeNumber,
          icon: const Icon(Icons.edit_outlined, size: 20),
          label: Text(l10n.editButton),
        ),
      ),
      const SizedBox(height: AppSpacing.s3),
      CodeField(controller: _code, autofocus: true),
    ],
  );
}
