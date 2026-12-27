import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/device/biometric_auth.dart';
import '../../../core/storage/session_store.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../complaints/presentation/complaints_screen.dart';
import '../../figures/presentation/figures_screen.dart';
import '../../loans/presentation/loans_screen.dart';
import '../../loans/presentation/portfolio_screen.dart';
import '../../market/presentation/browse_screen.dart';
import '../../market/presentation/pledges_screen.dart';
import '../../messages/data/messages_repository.dart';
import '../../messages/presentation/messages_screen.dart';
import '../../payment_account/presentation/payment_account_screen.dart';
import '../../registration/data/registration_controller.dart';
import '../../registration/domain/registration.dart';
import '../../registration/presentation/error_text.dart';
import '../../registration/presentation/registration_scaffold.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/presentation/borrow_screen.dart';
import '../../requests/presentation/lend_screen.dart';
import '../../requests/presentation/limit_card.dart';
import '../../requests/presentation/my_requests_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/app_lock.dart';
import 'account_card.dart';
import 'password_screen.dart';

/// Home of an approved user: borrow and lend, their details, login settings.
class AccountHomeScreen extends ConsumerStatefulWidget {
  const AccountHomeScreen({super.key, required this.registration});
  final Registration registration;

  @override
  ConsumerState<AccountHomeScreen> createState() => _AccountHomeScreenState();
}

class _AccountHomeScreenState extends ConsumerState<AccountHomeScreen> {
  bool _changingPassword = false;

  /// Null while it is being read or changed.
  bool? _fingerprint;

  /// Our team may have written while the app was in the background.
  late final _lifecycle = AppLifecycleListener(onResume: _countMessages);

  @override
  void initState() {
    super.initState();
    _lifecycle;
    _readFingerprint();
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  void _countMessages() => ref.invalidate(unreadProvider);

  Future<void> _open(Widget page) async {
    await openPage(context, page);
    if (!mounted) return;
    _countMessages();
    // A request or a payment may have changed what is left to borrow.
    ref.invalidate(myLimitProvider);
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

  void _closePassword() => setState(() => _changingPassword = false);

  @override
  Widget build(BuildContext context) {
    if (_changingPassword) {
      return PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) _closePassword();
        },
        child: PasswordScreen(onDone: _closePassword),
      );
    }
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final registration = widget.registration;
    final personal = registration.personal!;
    return RegistrationScaffold(
      body: SheetPage(
        hero: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              l10n.homeGreeting(personal.firstName),
              style: text.headlineMedium?.copyWith(color: Colors.white),
            ),
            const SizedBox(height: AppSpacing.s4),
            AccountCard(
              name:
                  registration.nid?.fullName ??
                  '${personal.firstName} ${personal.lastName}',
              phone: registration.phone,
            ),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Card(
              child: ListTile(
                leading: const Icon(Icons.notifications_outlined),
                title: Text(l10n.messagesTitle),
                subtitle: Text(l10n.messagesHelp),
                trailing: switch (ref.watch(unreadProvider).value ?? 0) {
                  0 => const Icon(Icons.chevron_right),
                  final count => StatusBadge(
                    AppStatus.pending,
                    label: l10n.newMessages(count),
                  ),
                },
                onTap: () => _open(const MessagesScreen()),
              ),
            ),
            if (registration.canBorrow) LimitCard(onOpen: _open),
            if (registration.canBorrow || registration.canLend) ...[
              FormSection(l10n.homeLoans),
              Card(
                child: Column(
                  children: [
                    if (registration.canBorrow) ...[
                      _link(
                        Icons.south_west,
                        l10n.borrowTitle,
                        l10n.borrowTileHelp,
                        const BorrowScreen(),
                      ),
                      const Divider(),
                      _link(
                        Icons.payments_outlined,
                        l10n.myLoans,
                        l10n.myLoansHelp,
                        const LoansScreen(),
                      ),
                      const Divider(),
                    ],
                    if (registration.canLend) ...[
                      _link(
                        Icons.north_east,
                        l10n.lendTitle,
                        l10n.lendTileHelp,
                        const LendScreen(),
                      ),
                      const Divider(),
                      _link(
                        Icons.search,
                        l10n.findLoans,
                        l10n.findLoansHelp,
                        const BrowseScreen(),
                      ),
                      const Divider(),
                      _link(
                        Icons.handshake_outlined,
                        l10n.myPledges,
                        l10n.myPledgesHelp,
                        const PledgesScreen(),
                      ),
                      const Divider(),
                      _link(
                        Icons.savings_outlined,
                        l10n.myEarnings,
                        l10n.myEarningsHelp,
                        const PortfolioScreen(),
                      ),
                      const Divider(),
                    ],
                    _link(
                      Icons.list_alt,
                      l10n.myRequests,
                      l10n.myRequestsHelp,
                      const MyRequestsScreen(),
                    ),
                  ],
                ),
              ),
            ],
            FormSection(l10n.homeHelp),
            Card(
              child: Column(
                children: [
                  _link(
                    Icons.insights,
                    l10n.figuresTitle,
                    l10n.figuresLinkHelp,
                    const FiguresScreen(),
                  ),
                  const Divider(),
                  _link(
                    Icons.feedback_outlined,
                    l10n.complaintsTitle,
                    l10n.complaintsHelp,
                    const ComplaintsScreen(),
                  ),
                ],
              ),
            ),
            FormSection(l10n.homeDetails),
            Card(
              child: Column(
                children: [
                  if (registration.nid case final nid?) ...[
                    _detail(
                      Icons.badge_outlined,
                      l10n.nidNumber,
                      nid.nidNumber,
                    ),
                    const Divider(),
                  ],
                  _detail(
                    Icons.home_outlined,
                    l10n.municipality,
                    '${personal.municipality}-${personal.ward}, ${personal.district}',
                  ),
                  const Divider(),
                  _link(
                    Icons.account_balance_outlined,
                    l10n.bankAccountTitle,
                    l10n.bankAccountHelp,
                    const PaymentAccountScreen(),
                  ),
                ],
              ),
            ),
            FormSection(l10n.homeSecurity),
            Card(
              child: Column(
                children: [
                  SwitchListTile(
                    secondary: const Icon(Icons.fingerprint),
                    title: Text(l10n.fingerprintLogin),
                    subtitle: Text(l10n.fingerprintLoginHelp),
                    value: _fingerprint ?? false,
                    onChanged: _fingerprint == null ? null : _setFingerprint,
                  ),
                  const Divider(),
                  ListTile(
                    leading: const Icon(Icons.lock_outline),
                    title: Text(l10n.changePasswordTitle),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => setState(() => _changingPassword = true),
                  ),
                ],
              ),
            ),
            OutlinedButton.icon(
              onPressed: () => ref.read(appLockProvider.notifier).lock(),
              icon: const Icon(Icons.logout),
              label: Text(l10n.logOut),
            ),
          ],
        ),
      ),
    );
  }

  Widget _link(IconData icon, String title, String help, Widget page) =>
      ListTile(
        leading: Icon(icon),
        title: Text(title),
        subtitle: Text(help),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => _open(page),
      );

  Widget _detail(IconData icon, String label, String value) => ListTile(
    leading: Icon(icon),
    title: Text(label, style: Theme.of(context).textTheme.bodySmall),
    subtitle: Text(value, style: Theme.of(context).textTheme.bodyLarge),
  );
}
