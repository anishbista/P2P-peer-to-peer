import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/device/biometric_auth.dart';
import '../../../core/localization/locale_controller.dart';
import '../../../core/storage/session_store.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../l10n/app_localizations.dart';
import '../../complaints/presentation/complaints_screen.dart';
import '../../figures/presentation/figures_screen.dart';
import '../../payment_account/presentation/payment_account_screen.dart';
import '../../registration/data/registration_controller.dart';
import '../../registration/domain/registration.dart';
import '../../registration/presentation/error_text.dart';
import '../data/app_lock.dart';
import 'account_card.dart';

/// "Profile": who the user is, bank account, security, help and log out.
class ProfileTab extends ConsumerStatefulWidget {
  const ProfileTab({
    super.key,
    required this.registration,
    required this.onOpen,
    required this.onChangePassword,
  });

  final Registration registration;
  final Future<void> Function(Widget page) onOpen;
  final VoidCallback onChangePassword;

  @override
  ConsumerState<ProfileTab> createState() => _ProfileTabState();
}

class _ProfileTabState extends ConsumerState<ProfileTab> {
  /// Null while it is being read or changed.
  bool? _fingerprint;

  @override
  void initState() {
    super.initState();
    _readFingerprint();
  }

  Future<void> _readFingerprint() async {
    final on = await ref.read(sessionStoreProvider).isBiometricEnabled();
    if (mounted) setState(() => _fingerprint = on);
  }

  Future<void> _setFingerprint(bool on) async {
    final l10n = AppLocalizations.of(context);
    final messenger = ScaffoldMessenger.of(context);
    final biometrics = ref.read(biometricAuthProvider);
    void show(String text) =>
        messenger.showSnackBar(SnackBar(content: Text(text)));

    setState(() => _fingerprint = null);
    try {
      if (on && !await biometrics.isAvailable()) {
        show(l10n.fingerprintMissing);
      } else if (on && !await biometrics.authenticate(l10n.biometricReason)) {
        show(l10n.biometricFailed);
      } else if (mounted) {
        await ref.read(registrationProvider.notifier).setBiometric(enabled: on);
      }
    } catch (error) {
      show(errorText(l10n, error));
    }
    if (mounted) await _readFingerprint();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final registration = widget.registration;
    final personal = registration.personal!;
    final isNepali = Localizations.localeOf(context).languageCode == 'ne';
    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        AppSpacing.s4,
        AppSpacing.s4,
        AppSpacing.s4,
        AppSpacing.s4 + MediaQuery.paddingOf(context).bottom,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          AccountCard(
            name:
                registration.nid?.fullName ??
                '${personal.firstName} ${personal.lastName}',
            phone: registration.phone,
          ),
          const SizedBox(height: AppSpacing.s4),
          FormSection(l10n.homeDetails),
          _card([
            if (registration.nid case final nid?)
              _detail(Icons.badge_outlined, l10n.nidNumber, nid.nidNumber),
            _detail(
              Icons.home_outlined,
              l10n.municipality,
              '${personal.municipality}-${personal.ward}, ${personal.district}',
            ),
            _link(
              Icons.account_balance_outlined,
              l10n.bankAccountTitle,
              l10n.bankAccountHelp,
              const PaymentAccountScreen(),
            ),
          ]),
          FormSection(l10n.homeSecurity),
          _card([
            SwitchListTile(
              secondary: const Icon(Icons.fingerprint),
              title: Text(l10n.fingerprintLogin),
              subtitle: Text(l10n.fingerprintLoginHelp),
              value: _fingerprint ?? false,
              onChanged: _fingerprint == null ? null : _setFingerprint,
            ),
            ListTile(
              leading: const Icon(Icons.lock_outline),
              title: Text(l10n.changePasswordTitle),
              trailing: const Icon(Icons.chevron_right),
              onTap: widget.onChangePassword,
            ),
          ]),
          FormSection(l10n.lookTitle),
          _card([
            _look(AppLook.danphe, l10n.lookDanphe, l10n.lookDanpheHelp),
            _look(AppLook.blue, l10n.lookBlue, l10n.lookBlueHelp),
          ]),
          FormSection(l10n.homeHelp),
          _card([
            ListTile(
              leading: const Icon(Icons.language),
              title: Text(l10n.changeLanguage),
              trailing: Text(isNepali ? 'English' : 'नेपाली'),
              onTap: () => ref
                  .read(localeProvider.notifier)
                  .choose(isNepali ? 'en' : 'ne'),
            ),
            _link(
              Icons.insights,
              l10n.figuresTitle,
              l10n.figuresLinkHelp,
              const FiguresScreen(),
            ),
            _link(
              Icons.feedback_outlined,
              l10n.complaintsTitle,
              l10n.complaintsHelp,
              const ComplaintsScreen(),
            ),
          ]),
          OutlinedButton.icon(
            onPressed: () => ref.read(appLockProvider.notifier).lock(),
            icon: const Icon(Icons.logout),
            label: Text(l10n.logOut),
          ),
        ],
      ),
    );
  }

  Widget _card(List<Widget> rows) => Card(
    child: Column(
      children: [
        for (final (index, row) in rows.indexed) ...[
          if (index > 0) const Divider(),
          row,
        ],
      ],
    ),
  );

  /// One look to choose, shown by its own colours.
  Widget _look(AppLook look, String title, String help) {
    final colors = Look.of(look);
    final isChosen = ref.watch(lookProvider) == look;
    return Semantics(
      selected: isChosen,
      inMutuallyExclusiveGroup: true,
      child: ListTile(
        leading: Container(
          width: 40,
          height: 40,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              stops: const [0.5, 0.5],
              colors: [colors.primary, colors.copper],
            ),
          ),
        ),
        title: Text(title),
        subtitle: Text(help),
        trailing: Icon(
          isChosen ? Icons.check_circle : Icons.circle_outlined,
          color: isChosen ? context.look.link : context.look.borderStrong,
        ),
        onTap: () => ref.read(lookProvider.notifier).choose(look),
      ),
    );
  }

  Widget _link(IconData icon, String title, String help, Widget page) =>
      ListTile(
        leading: Icon(icon),
        title: Text(title),
        subtitle: Text(help),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => widget.onOpen(page),
      );

  Widget _detail(IconData icon, String label, String value) => ListTile(
    leading: Icon(icon),
    title: Text(label, style: Theme.of(context).textTheme.bodySmall),
    subtitle: Text(value, style: Theme.of(context).textTheme.bodyLarge),
  );
}
