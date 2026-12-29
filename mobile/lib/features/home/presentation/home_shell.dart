import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/platform_settings.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../l10n/app_localizations.dart';
import '../../account/presentation/password_screen.dart';
import '../../account/presentation/profile_tab.dart';
import '../../loans/data/loans_repository.dart';
import '../../loans/presentation/loans_screen.dart';
import '../../loans/presentation/portfolio_screen.dart';
import '../../market/presentation/browse_screen.dart';
import '../../messages/data/messages_repository.dart';
import '../../registration/domain/registration.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/presentation/borrow_screen.dart';
import '../../requests/presentation/lend_screen.dart';
import '../../requests/presentation/my_requests_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/amounts.dart';
import 'home_bar.dart';
import 'home_tab.dart';

/// What an approved user sees after login: the tabs and the floating bar.
class HomeShell extends ConsumerStatefulWidget {
  const HomeShell({super.key, required this.registration});
  final Registration registration;

  @override
  ConsumerState<HomeShell> createState() => _HomeShellState();
}

enum _Tab { home, loans, requests, profile }

class _HomeShellState extends ConsumerState<HomeShell> {
  _Tab _tab = _Tab.home;

  /// Tabs are built when they are opened first, and then keep their place.
  final _opened = {_Tab.home};
  bool _changingPassword = false;

  /// Which side someone who borrows and lends looks at.
  late bool _isLending = !widget.registration.canBorrow;

  /// Anything may have happened while the app was in the background.
  late final AppLifecycleListener _lifecycle;

  /// False while another page lies on top.
  bool _isOnTop = true;

  bool get _hasRole =>
      widget.registration.canBorrow || widget.registration.canLend;

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(onResume: _readAgain);
  }

  /// Whatever page was open, from any tab, may have changed something.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final isOnTop = ModalRoute.of(context)?.isCurrent ?? true;
    if (isOnTop && !_isOnTop) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _readAgain();
      });
    }
    _isOnTop = isOnTop;
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  /// The old values stay on the screen until the new ones are there.
  void _readAgain() {
    ref
      ..invalidate(unreadProvider)
      ..invalidate(loansProvider)
      ..invalidate(portfolioProvider)
      ..invalidate(myRequestsProvider)
      ..invalidate(myLimitProvider)
      ..invalidate(platformSettingsProvider)
      ..invalidate(hourProvider);
  }

  Future<void> _open(Widget page) => openPage(context, page);

  void _choose(_Tab tab) {
    setState(() {
      _tab = tab;
      _opened.add(tab);
    });
    _readAgain();
  }

  void _setLending(bool isLending) => setState(() => _isLending = isLending);

  void _closePassword() => setState(() => _changingPassword = false);

  Future<void> _new() async {
    final l10n = AppLocalizations.of(context);
    final registration = widget.registration;
    final choices = [
      if (registration.canBorrow)
        (
          Icons.south_west,
          l10n.borrowTitle,
          l10n.borrowTileHelp,
          const BorrowScreen(),
        ),
      if (registration.canLend) ...[
        (
          Icons.north_east,
          l10n.lendTitle,
          l10n.lendTileHelp,
          const LendScreen(),
        ),
        (
          Icons.search,
          l10n.findLoans,
          l10n.findLoansHelp,
          const BrowseScreen(),
        ),
      ],
    ];
    if (choices.length == 1) return _open(choices.single.$4);
    final page = await showModalBottomSheet<Widget>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.only(bottom: AppSpacing.s4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final (icon, title, help, page) in choices)
                ListTile(
                  leading: CircleAvatar(
                    backgroundColor: context.look.primarySoft,
                    foregroundColor: context.look.primary,
                    child: Icon(icon),
                  ),
                  title: Text(title),
                  subtitle: Text(help),
                  onTap: () => Navigator.pop(context, page),
                ),
            ],
          ),
        ),
      ),
    );
    if (page != null && mounted) await _open(page);
  }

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
    final tabs = _hasRole ? _Tab.values : const [_Tab.home, _Tab.profile];
    return PopScope(
      // Back leads to the home tab first, then out of the app.
      canPop: _tab == _Tab.home,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _choose(_Tab.home);
      },
      child: Scaffold(
        extendBody: true,
        body: IndexedStack(
          index: tabs.indexOf(_tab),
          sizing: StackFit.expand,
          children: [
            for (final tab in tabs)
              _opened.contains(tab) ? _body(tab) : const SizedBox.shrink(),
          ],
        ),
        bottomNavigationBar: HomeBar(
          tabs: [for (final tab in tabs) _look(l10n, tab)],
          current: tabs.indexOf(_tab),
          onChoose: (index) => _choose(tabs[index]),
          newLabel: l10n.navNew,
          onNew: _hasRole ? _new : null,
        ),
      ),
    );
  }

  HomeTab _look(AppLocalizations l10n, _Tab tab) => switch (tab) {
    _Tab.home => (
      icon: Icons.home_outlined,
      chosen: Icons.home,
      label: l10n.navHome,
    ),
    _Tab.loans when _isLending => (
      icon: Icons.savings_outlined,
      chosen: Icons.savings,
      label: l10n.navEarnings,
    ),
    _Tab.loans => (
      icon: Icons.account_balance_wallet_outlined,
      chosen: Icons.account_balance_wallet,
      label: l10n.navLoans,
    ),
    _Tab.requests => (
      icon: Icons.receipt_long_outlined,
      chosen: Icons.receipt_long,
      label: l10n.navRequests,
    ),
    _Tab.profile => (
      icon: Icons.person_outline,
      chosen: Icons.person,
      label: l10n.navProfile,
    ),
  };

  Widget _body(_Tab tab) => switch (tab) {
    _Tab.home => HomeTabPage(
      registration: widget.registration,
      isLending: _isLending,
      onLending: _setLending,
      onOpen: _open,
      onSeeLoans: () => _choose(_Tab.loans),
      onSeeProfile: () => _choose(_Tab.profile),
      onRefresh: _readAgain,
    ),
    _Tab.loans => _isLending ? const PortfolioScreen() : const LoansScreen(),
    _Tab.requests => const MyRequestsScreen(),
    _Tab.profile => ProfileTab(
      registration: widget.registration,
      onOpen: _open,
      onChangePassword: () => setState(() => _changingPassword = true),
    ),
  };
}
