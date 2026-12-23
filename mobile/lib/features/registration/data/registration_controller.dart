import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/storage/session_store.dart';
import '../domain/registration.dart';
import 'registration_repository.dart';

/// Holds the signed-in user's registration, or null when signed out.
/// The server decides the current step; screens only follow it.
class RegistrationController extends AsyncNotifier<Registration?> {
  RegistrationRepository get _repository =>
      ref.read(registrationRepositoryProvider);
  SessionStore get _session => ref.read(sessionStoreProvider);
  ApiClient get _api => ref.read(apiClientProvider);

  @override
  Future<Registration?> build() async {
    final token = await _session.readToken();
    _api.authToken = token;
    if (token == null) return null;
    try {
      final registration = await _repository.fetch();
      await _rememberPassword(registration);
      return registration;
    } on ApiException catch (error) {
      if (error.statusCode != 401) rethrow;
      await _clearSession();
      return null;
    }
  }

  Future<void> verifyOtp(String phone, String code) async {
    await _start(await _repository.verifyOtp(phone, code));
  }

  Future<void> login(String phone, String password) async {
    await _settle();
    await _start(await _repository.login(phone, password));
  }

  Future<void> resetPassword(String phone, String code, String password) async {
    await _settle();
    await _start(await _repository.resetPassword(phone, code, password));
  }

  Future<void> setPassword(String password, {String current = ''}) async =>
      _start(await _repository.setPassword(password, current: current));

  /// Asks the server again, e.g. whether the application was approved.
  Future<void> refresh() => save((repository) => repository.fetch());

  /// On the login screen the old session may still be loading. Let it finish
  /// first, so it cannot overwrite the new one.
  Future<void> _settle() async {
    try {
      await future;
    } catch (_) {
      // The login that follows replaces whatever failed.
    }
  }

  Future<void> _start(Session session) async {
    _api.authToken = session.token;
    await _session.writeToken(session.token);
    await _rememberPassword(session.registration);
    state = AsyncData(session.registration);
  }

  /// From now on this phone opens with the login screen.
  Future<void> _rememberPassword(Registration registration) async {
    if (registration.hasPassword) {
      await _session.writeLoginPhone(registration.phone);
    }
  }

  /// Runs one repository call and moves to whatever step the server returns.
  /// Errors go back to the screen, which shows them.
  Future<void> save(
    Future<Registration> Function(RegistrationRepository repository) call,
  ) async {
    try {
      state = AsyncData(await call(_repository));
    } on ApiException catch (error) {
      if (error.statusCode == 401) await signOut();
      rethrow;
    }
  }

  Future<void> setBiometric({required bool enabled}) =>
      save((repository) async {
        final registration = await repository.setBiometric(enabled: enabled);
        await _session.setBiometricEnabled(enabled);
        return registration;
      });

  Future<void> signOut() async {
    await _clearSession();
    state = const AsyncData(null);
  }

  Future<void> _clearSession() async {
    _api.authToken = null;
    await _session.clear();
  }
}

final registrationProvider =
    AsyncNotifierProvider<RegistrationController, Registration?>(
      RegistrationController.new,
      // The screen shows a "Try again" button instead of silent retries.
      retry: (_, _) => null,
    );

/// Runs [call]. An ended session signs the user out, as in the sign-up.
Future<T> signedIn<T>(Ref ref, Future<T> Function() call) async {
  try {
    return await call();
  } on ApiException catch (error) {
    if (error.statusCode == 401) {
      await ref.read(registrationProvider.notifier).signOut();
    }
    rethrow;
  }
}
