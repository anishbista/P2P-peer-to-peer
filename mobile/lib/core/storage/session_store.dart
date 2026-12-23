import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Login token and fingerprint setting, kept in the phone's secure storage.
class SessionStore {
  const SessionStore();

  static const _storage = FlutterSecureStorage();
  static const _tokenKey = 'auth_token';
  static const _biometricKey = 'biometric_enabled';
  static const _loginPhoneKey = 'login_phone';

  Future<String?> readToken() => _storage.read(key: _tokenKey);

  Future<void> writeToken(String token) =>
      _storage.write(key: _tokenKey, value: token);

  Future<bool> isBiometricEnabled() async =>
      await _storage.read(key: _biometricKey) == 'true';

  Future<void> setBiometricEnabled(bool enabled) =>
      _storage.write(key: _biometricKey, value: '$enabled');

  /// The number that logs in with a password on this phone, if any.
  Future<String?> readLoginPhone() => _storage.read(key: _loginPhoneKey);

  Future<void> writeLoginPhone(String phone) =>
      _storage.write(key: _loginPhoneKey, value: phone);

  Future<void> clear() async {
    await _storage.delete(key: _tokenKey);
    await _storage.delete(key: _biometricKey);
    await _storage.delete(key: _loginPhoneKey);
  }
}

final sessionStoreProvider = Provider<SessionStore>(
  (ref) => const SessionStore(),
);
