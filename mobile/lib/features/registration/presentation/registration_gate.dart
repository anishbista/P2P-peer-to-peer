import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/device/biometric_auth.dart';
import '../../../core/localization/locale_controller.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/weave.dart';
import '../../../l10n/app_localizations.dart';
import '../data/registration_controller.dart';
import '../../account/data/app_lock.dart';
import '../../account/presentation/login_screen.dart';
import 'error_text.dart';
import 'language_screen.dart';
import 'registration_flow_screen.dart';
import 'registration_scaffold.dart';
import 'sign_in_screen.dart';

/// The app's first widget: language, then lock, then sign-in or registration.
class RegistrationGate extends ConsumerWidget {
  const RegistrationGate({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (ref.watch(localeProvider) == null) return const LanguageScreen();
    const loading = _LoadingScreen();

    final lock = ref.watch(appLockProvider);
    if (lock.isLoading) return loading;
    // If secure storage cannot be read, stay locked rather than open.
    if (lock.hasError) return const _LockScreen();
    if (lock.value case final login?) {
      final phone = login.phone;
      return phone == null
          ? const _LockScreen()
          : LoginScreen(savedPhone: phone, fingerprint: login.fingerprint);
    }

    return ref
        .watch(registrationProvider)
        .when(
          skipLoadingOnRefresh: false,
          loading: () => loading,
          error: (error, _) => _ErrorScreen(error: error),
          data: (registration) => registration == null
              ? const SignInScreen()
              : RegistrationFlowScreen(registration: registration),
        );
  }
}

/// Fingerprint lock for users who do not have a password yet.
class _LockScreen extends ConsumerStatefulWidget {
  const _LockScreen();

  @override
  ConsumerState<_LockScreen> createState() => _LockScreenState();
}

class _LockScreenState extends ConsumerState<_LockScreen> {
  bool _failed = false;

  Future<void> _unlock() async {
    final reason = AppLocalizations.of(context).biometricReason;
    final ok = await ref.read(biometricAuthProvider).authenticate(reason);
    if (!mounted) return;
    if (ok) {
      ref.read(appLockProvider.notifier).unlock();
    } else {
      setState(() => _failed = true);
    }
  }

  /// For a changed or broken fingerprint: signs out, so the OTP is needed.
  Future<void> _usePhone() => ref.read(appLockProvider.notifier).forget();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RegistrationScaffold(
      body: SheetPage(
        hero: _centredHero(Icons.fingerprint, l10n.unlockTitle, context),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_failed) Notice.error(l10n.biometricFailed),
            FilledButton.icon(
              onPressed: _unlock,
              icon: const Icon(Icons.fingerprint),
              label: Text(l10n.unlockButton),
            ),
            const SizedBox(height: AppSpacing.s2),
            TextButton(onPressed: _usePhone, child: Text(l10n.usePhoneInstead)),
          ],
        ),
      ),
    );
  }
}

Widget _centredHero(IconData icon, String title, BuildContext context) =>
    Column(
      children: [
        const SizedBox(height: AppSpacing.s6),
        IconBadge(icon, large: true, onField: true),
        const SizedBox(height: AppSpacing.s4),
        Text(
          title,
          textAlign: TextAlign.center,
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(color: Colors.white),
        ),
        const SizedBox(height: AppSpacing.s6),
      ],
    );

/// Brand on the woven field while saved data is read.
class _LoadingScreen extends StatelessWidget {
  const _LoadingScreen();

  @override
  Widget build(BuildContext context) => WovenField(
    child: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          BrandMark(height: 64),
          SizedBox(height: AppSpacing.s6),
          CircularProgressIndicator(color: context.look.copper, strokeWidth: 3),
        ],
      ),
    ),
  );
}

class _ErrorScreen extends ConsumerWidget {
  const _ErrorScreen({required this.error});
  final Object error;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RegistrationScaffold(
      body: SheetPage(
        hero: _centredHero(Icons.cloud_off_outlined, l10n.errorTitle, context),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Notice.error(errorText(l10n, error)),
            FilledButton(
              onPressed: () => ref.invalidate(registrationProvider),
              child: Text(l10n.retryButton),
            ),
          ],
        ),
      ),
    );
  }
}
