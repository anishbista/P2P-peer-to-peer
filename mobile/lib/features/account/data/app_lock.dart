import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/storage/session_store.dart';
import '../../registration/data/registration_controller.dart';

/// How to open the app: `phone` is set when a password can be used.
typedef SavedLogin = ({String? phone, bool fingerprint});

/// The login needed before anything is shown, or null when the app is open.
class AppLock extends AsyncNotifier<SavedLogin?> {
  @override
  Future<SavedLogin?> build() async {
    final session = ref.read(sessionStoreProvider);
    final phone = await session.readLoginPhone();
    final fingerprint = await session.isBiometricEnabled();
    if (phone == null && !fingerprint) return null;
    return (phone: phone, fingerprint: fingerprint);
  }

  void unlock() => state = const AsyncData(null);

  /// Removes the account from this phone. Reloading the registration also
  /// drops any request the old session still has running.
  Future<void> forget() async {
    await ref.read(sessionStoreProvider).clear();
    ref.invalidate(registrationProvider);
    unlock();
  }

  /// Log out: the account stays on this phone behind the login screen.
  void lock() {
    ref.invalidate(registrationProvider);
    ref.invalidateSelf();
  }
}

final appLockProvider = AsyncNotifierProvider<AppLock, SavedLogin?>(
  AppLock.new,
  retry: (_, _) => null,
);
