import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/core/device/biometric_auth.dart';
import 'package:p2p_mobile/core/device/pdf_picker.dart';
import 'package:p2p_mobile/core/device/photo_picker.dart';
import 'package:p2p_mobile/core/storage/session_store.dart';
import 'package:p2p_mobile/features/messages/data/messages_repository.dart';
import 'package:p2p_mobile/features/messages/domain/messages.dart';
import 'package:p2p_mobile/features/payment_account/data/payment_account_repository.dart';
import 'package:p2p_mobile/features/payment_account/domain/payment_account.dart';
import 'package:p2p_mobile/features/registration/data/registration_repository.dart';
import 'package:p2p_mobile/features/registration/domain/registration.dart';

final personal = PersonalDetails(
  firstName: 'Sita',
  middleName: '',
  lastName: 'Rai',
  dateOfBirth: DateTime(1995, 5),
  gender: 'female',
  email: '',
  province: 'bagmati',
  district: 'Kathmandu',
  municipality: 'Kathmandu',
  ward: 10,
);

final nid = NidDetails(
  nidNumber: '123-456-789-0',
  fullName: 'Sita Rai',
  fullNameNe: 'सीता राई',
  dateOfBirth: DateTime(1995, 5),
  gender: 'female',
  citizenshipNumber: '27-01-75-01234',
  permanentAddress: 'Kathmandu-10',
  fatherName: 'Father Rai',
  motherName: 'Mother Rai',
);

/// A registration that has completed every step before [step].
Registration registrationAt(
  RegistrationStep step, {
  TdsDetails? tds,
  bool tdsSkipped = false,
  RegistrationStatus? status,
  bool hasPassword = false,
  String rejectionReason = '',
  Set<String> roles = const {},
}) => Registration(
  phone: '+9779812345678',
  status:
      status ??
      (step.index > RegistrationStep.review.index
          ? RegistrationStatus.submitted
          : RegistrationStatus.inProgress),
  hasPassword: hasPassword,
  roles: roles,
  rejectionReason: rejectionReason,
  currentStep: step,
  completedSteps: RegistrationStep.values.take(step.index).toSet(),
  personal: step.index > 0 ? personal : null,
  nid: step.index > 1 ? nid : null,
  tds: tds,
  tdsSkipped: tdsSkipped,
);

Registration approved({
  bool hasPassword = false,
  Set<String> roles = const {'Borrower', 'Lender'},
}) => registrationAt(
  RegistrationStep.done,
  status: RegistrationStatus.approved,
  hasPassword: hasPassword,
  roles: roles,
);

/// Answers like the server; records what the app sent.
class FakeRepository implements RegistrationRepository {
  FakeRepository([this.current]);

  Registration? current;
  int otpRequests = 0;
  String? uploadedNid;
  bool? nidConsent;
  Object? nidError;
  PersonalDetails? savedPersonal;
  IncomeDetails? savedIncome;
  bool? biometricEnabled;

  Registration _goTo(
    RegistrationStep step, {
    TdsDetails? tds,
    bool tdsSkipped = false,
  }) => current = registrationAt(step, tds: tds, tdsSkipped: tdsSkipped);

  /// Editing an earlier step keeps the later ones, like the server does.
  Registration _advance(RegistrationStep next) {
    final step = current?.currentStep ?? next;
    return _goTo(step.index > next.index ? step : next);
  }

  @override
  Future<void> requestOtp(String phone, {required bool termsAccepted}) async =>
      otpRequests++;

  @override
  Future<Session> verifyOtp(String phone, String code) async {
    if (code != '123456') throw ApiException(400, '{"code": "otp_invalid"}');
    return (token: 'token', registration: _goTo(RegistrationStep.personal));
  }

  @override
  Future<Registration> fetch() async => current!;

  @override
  Future<Registration> savePersonal(PersonalDetails details) async {
    savedPersonal = details;
    return _advance(RegistrationStep.nidUpload);
  }

  @override
  Future<Registration> uploadNid(String frontPath) async {
    uploadedNid = frontPath;
    return _goTo(RegistrationStep.nidConfirm);
  }

  @override
  Future<Registration> confirmNid(
    NidDetails details, {
    required bool consent,
  }) async {
    nidConsent = consent;
    if (nidError != null) throw nidError!;
    return _advance(RegistrationStep.face);
  }

  @override
  Future<Registration> verifyFace(String selfiePath) async =>
      _advance(RegistrationStep.income);

  @override
  Future<Registration> saveIncome(IncomeDetails details) async {
    savedIncome = details;
    return _goTo(RegistrationStep.tds);
  }

  @override
  Future<Registration> uploadTds(String imagePath) async => _goTo(
    RegistrationStep.tds,
    tds: const TdsDetails(
      fiscalYear: '2082/83',
      employer: 'Acme Nepal',
      pan: '301234567',
      grossIncome: '960000.00',
      taxDeducted: '48000.00',
    ),
  );

  @override
  Future<Registration> confirmTds(TdsDetails details) async =>
      _goTo(RegistrationStep.review, tds: details);

  @override
  Future<Registration> skipTds() async =>
      _goTo(RegistrationStep.review, tdsSkipped: true);

  @override
  Future<Registration> submit({required bool declarationAccepted}) async =>
      _goTo(RegistrationStep.biometric);

  @override
  Future<Registration> setBiometric({required bool enabled}) async {
    biometricEnabled = enabled;
    return current?.status == RegistrationStatus.approved
        ? current!
        : _goTo(RegistrationStep.done);
  }

  @override
  Future<Registration> reopen() async => _goTo(RegistrationStep.review);

  /// The only password [login] accepts.
  String password = 'himal-river-42';
  String? forgotPhone;
  String? loginPhone;

  Session _approvedSession() =>
      (token: 'new-token', registration: current = approved(hasPassword: true));

  @override
  Future<Session> login(String phone, String password) async {
    loginPhone = phone;
    if (password != this.password) {
      throw ApiException(400, '{"code": "login_failed"}');
    }
    return _approvedSession();
  }

  @override
  Future<Session> setPassword(String newPassword, {String current = ''}) async {
    if (this.current!.hasPassword && current != password) {
      throw ApiException(400, '{"code": "password_wrong"}');
    }
    password = newPassword;
    return _approvedSession();
  }

  @override
  Future<void> forgotPassword(String phone) async => forgotPhone = phone;

  @override
  Future<Session> resetPassword(
    String phone,
    String code,
    String newPassword,
  ) async {
    if (code != '123456') throw ApiException(400, '{"code": "otp_invalid"}');
    password = newPassword;
    return _approvedSession();
  }
}

class FakeSessionStore implements SessionStore {
  FakeSessionStore({this.token, this.biometric = false, this.loginPhone});
  String? loginPhone;
  String? token;
  bool biometric;

  @override
  Future<String?> readToken() async => token;
  @override
  Future<void> writeToken(String value) async => token = value;
  @override
  Future<bool> isBiometricEnabled() async => biometric;
  @override
  Future<void> setBiometricEnabled(bool enabled) async => biometric = enabled;
  @override
  Future<String?> readLoginPhone() async => loginPhone;
  @override
  Future<void> writeLoginPhone(String phone) async => loginPhone = phone;
  @override
  Future<void> clear() async {
    loginPhone = null;
    token = null;
    biometric = false;
  }
}

class FakePhotoPicker implements PhotoPicker {
  @override
  Future<String?> pick({required bool fromCamera}) async => '/missing.jpg';
}

class FakeBiometricAuth implements BiometricAuth {
  FakeBiometricAuth({this.available = true, this.succeeds = true});
  bool available;
  bool succeeds;

  @override
  Future<bool> isAvailable() async => available;
  @override
  Future<bool> authenticate(String reason) async => succeeds;
}

class FakePdfPicker implements PdfPicker {
  /// Null: the user closed the picker.
  static String? path;

  @override
  Future<String?> pick() async => path;
}

class FakeMessages implements MessagesRepository {
  FakeMessages([this.all = const []]);
  List<Message> all;
  int? readUpTo;

  @override
  Future<int> unread() async => all
      .where((message) => !message.isRead && message.id > (readUpTo ?? 0))
      .length;

  @override
  Future<List<Message>> messages() async => all;

  @override
  Future<void> markRead(int upTo) async => readUpTo = upTo;
}

class FakePdfViewer extends StatefulWidget {
  const FakePdfViewer(this.bytes, {super.key, required this.onShown});
  final Uint8List bytes;
  final VoidCallback onShown;

  static Widget build(Uint8List bytes, VoidCallback onShown) =>
      FakePdfViewer(bytes, onShown: onShown);

  @override
  State<FakePdfViewer> createState() => _FakePdfViewerState();
}

class _FakePdfViewerState extends State<FakePdfViewer> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => widget.onShown());
  }

  @override
  Widget build(BuildContext context) =>
      Text('PDF of ${widget.bytes.length} bytes');
}

const nabil = PaymentAccount(
  provider: 'Nabil Bank',
  ending: '4321',
  holder: 'Sita Sharma',
);

class FakePaymentAccount implements PaymentAccountRepository {
  FakePaymentAccount({this.account});
  PaymentAccount? account;
  Object? error;
  final sent = <String>[];

  @override
  Future<MyPaymentAccount> mine() async {
    if (error != null) throw error!;
    return MyPaymentAccount(
      account: account,
      holder: 'Sita Sharma',
      banks: const {'nabil': 'Nabil Bank', 'nmb': 'NMB Bank'},
    );
  }

  @override
  Future<MyPaymentAccount> add(String provider, String number) async {
    sent.add('$provider $number');
    if (error != null) throw error!;
    account = PaymentAccount(
      provider: provider == 'nmb' ? 'NMB Bank' : 'Nabil Bank',
      ending: number.substring(number.length - 4),
      holder: 'Sita Sharma',
    );
    return mine();
  }
}
