import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../domain/registration.dart';

typedef Session = ({String token, Registration registration});

/// One method per endpoint. Every step returns the full, updated registration.
class RegistrationRepository {
  RegistrationRepository(this._api);
  final ApiClient _api;

  static const _base = '/api/registration';
  static const _auth = '/api/auth';

  Future<void> requestOtp(String phone, {required bool termsAccepted}) =>
      _api.postJson('$_base/otp/request/', {
        'phone': phone,
        'terms_accepted': termsAccepted,
      }, true);

  Future<Session> verifyOtp(String phone, String code) => _parseSession(
    _api.postJson('$_base/otp/verify/', {'phone': phone, 'code': code}),
  );

  Future<Registration> reopen() => _parse(_api.postJson('$_base/reopen/'));

  Future<Registration> fetch() => _parse(_api.getJson('$_base/'));

  Future<Registration> savePersonal(PersonalDetails details) =>
      _parse(_api.putJson('$_base/personal/', details.toJson()));

  Future<Registration> uploadNid(String frontPath) =>
      _parse(_api.postFiles('$_base/nid/', {'front_image': frontPath}));

  Future<Registration> confirmNid(
    NidDetails details, {
    required bool consent,
  }) => _parse(
    _api.putJson('$_base/nid/confirm/', {
      ...details.toJson(),
      'consent': consent,
    }),
  );

  Future<Registration> verifyFace(String selfiePath) =>
      _parse(_api.postFiles('$_base/face/', {'selfie': selfiePath}));

  Future<Registration> saveIncome(IncomeDetails details) =>
      _parse(_api.putJson('$_base/income/', details.toJson()));

  Future<Registration> uploadTds(String imagePath) =>
      _parse(_api.postFiles('$_base/tds/', {'image': imagePath}));

  Future<Registration> confirmTds(TdsDetails details) =>
      _parse(_api.putJson('$_base/tds/confirm/', details.toJson()));

  Future<Registration> skipTds() => _parse(_api.postJson('$_base/tds/skip/'));

  Future<Registration> submit({required bool declarationAccepted}) => _parse(
    _api.postJson('$_base/submit/', {
      'declaration_accepted': declarationAccepted,
    }, true),
  );

  Future<Registration> setBiometric({required bool enabled}) =>
      _parse(_api.putJson('$_base/biometric/', {'enabled': enabled}));

  // --- Password login, /api/auth/ ---

  Future<Session> login(String phone, String password) => _parseSession(
    _api.postJson('$_auth/login/', {'phone': phone, 'password': password}),
  );

  Future<Session> setPassword(String newPassword, {String current = ''}) =>
      _parseSession(
        _api.postJson('$_auth/password/', {
          'new_password': newPassword,
          'current_password': current,
        }),
      );

  Future<void> forgotPassword(String phone) =>
      _api.postJson('$_auth/password/forgot/', {'phone': phone}, true);

  Future<Session> resetPassword(
    String phone,
    String code,
    String newPassword,
  ) => _parseSession(
    _api.postJson('$_auth/password/reset/', {
      'phone': phone,
      'code': code,
      'new_password': newPassword,
    }),
  );

  Future<Session> _parseSession(Future<Map<String, dynamic>> response) async {
    final json = await response;
    return (
      token: json['token'] as String,
      registration: Registration.fromJson(
        json['registration'] as Map<String, dynamic>,
      ),
    );
  }

  Future<Registration> _parse(Future<Map<String, dynamic>> response) async =>
      Registration.fromJson(await response);
}

final registrationRepositoryProvider = Provider<RegistrationRepository>(
  (ref) => RegistrationRepository(ref.watch(apiClientProvider)),
);
