import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/core/api/api_client.dart';
import 'package:p2p_mobile/l10n/app_localizations.dart';
import 'package:p2p_mobile/l10n/app_localizations_en.dart';
import 'package:p2p_mobile/core/device/biometric_auth.dart';
import 'package:p2p_mobile/core/device/pdf_picker.dart';
import 'package:p2p_mobile/core/device/photo_picker.dart';
import 'package:p2p_mobile/core/device/pdf_viewer.dart';
import 'package:p2p_mobile/features/agreements/data/agreements_repository.dart';
import 'package:p2p_mobile/features/complaints/data/complaints_repository.dart';
import 'package:p2p_mobile/features/figures/data/figures_repository.dart';
import 'package:p2p_mobile/features/home/data/amounts.dart';
import 'package:p2p_mobile/features/loans/data/loans_repository.dart';
import 'package:p2p_mobile/features/market/data/market_repository.dart';
import 'package:p2p_mobile/features/messages/data/messages_repository.dart';
import 'package:p2p_mobile/features/money/data/money_repository.dart';
import 'package:p2p_mobile/core/localization/locale_controller.dart';
import 'package:p2p_mobile/core/platform/platform_settings.dart';
import 'package:p2p_mobile/core/storage/session_store.dart';
import 'package:p2p_mobile/features/payment_account/data/payment_account_repository.dart';
import 'package:p2p_mobile/features/registration/data/registration_repository.dart';
import 'package:p2p_mobile/features/registration/domain/registration.dart';
import 'package:p2p_mobile/features/registration/presentation/steps/face_scan.dart';
import 'package:p2p_mobile/features/requests/data/requests_repository.dart';
import 'package:p2p_mobile/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../loans/loans_test.dart' show FakeLoans;
import '../requests/requests_test.dart' show FakeRequests;
import 'fakes.dart';

Future<void> pumpApp(
  WidgetTester tester,
  FakeRepository repository, {
  String? language = 'en',
  FakeSessionStore? session,
  FakeBiometricAuth? biometrics,
  Size size = const Size(800, 2400),
  double textScale = 1,
  String scenario = 'LEGAL_CAP',
  RequestsRepository? requests,
  FakeMessages? messages,
  MarketRepository? market,
  AgreementsRepository? agreements,
  MoneyRepository? money,
  LoansRepository? loans,
  ComplaintsRepository? complaints,
  FiguresRepository? figures,
  FakePaymentAccount? paymentAccount,
  DateTime? today,
  String? look,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = textScale;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
  SharedPreferences.setMockInitialValues({
    'language': ?language,
    'look': ?look,
  });
  final preferences = await SharedPreferences.getInstance();
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sharedPreferencesProvider.overrideWithValue(preferences),
        registrationRepositoryProvider.overrideWithValue(repository),
        requestsRepositoryProvider.overrideWithValue(
          requests ?? FakeRequests(),
        ),
        if (market != null) marketRepositoryProvider.overrideWithValue(market),
        if (money != null) moneyRepositoryProvider.overrideWithValue(money),
        loansRepositoryProvider.overrideWithValue(
          loans ?? (FakeLoans()..isEmpty = true),
        ),
        hourProvider.overrideWithValue(9),
        if (complaints != null)
          complaintsRepositoryProvider.overrideWithValue(complaints),
        if (figures != null)
          figuresRepositoryProvider.overrideWithValue(figures),
        if (agreements != null)
          agreementsRepositoryProvider.overrideWithValue(agreements),
        paymentAccountRepositoryProvider.overrideWithValue(
          paymentAccount ?? FakePaymentAccount(account: nabil),
        ),
        // The real one needs a phone.
        pdfViewerProvider.overrideWithValue(FakePdfViewer.build),
        messagesRepositoryProvider.overrideWithValue(
          messages ?? FakeMessages(),
        ),
        pdfPickerProvider.overrideWithValue(FakePdfPicker()),
        platformSettingsProvider.overrideWith(
          (ref) async =>
              PlatformSettings(activeScenario: scenario, today: today),
        ),
        sessionStoreProvider.overrideWithValue(
          session ??
              FakeSessionStore(token: repository.current == null ? null : 't'),
        ),
        cameraListProvider.overrideWithValue(() async => []),
        photoPickerProvider.overrideWithValue(FakePhotoPicker()),
        biometricAuthProvider.overrideWithValue(
          biometrics ?? FakeBiometricAuth(),
        ),
      ],
      child: const P2PApp(),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.tap(find.text(text));
  await tester.pumpAndSettle();
}

/// Opens a page by its name from the home screen: over the bar at the bottom,
/// the round button, the bell or the profile.
Future<void> openFromHome(
  WidgetTester tester,
  String name, [
  AppLocalizations? texts,
]) async {
  final l10n = texts ?? AppLocalizationsEn();
  Future<void> tap(Finder finder) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> tapBar(String label) => tap(find.byTooltip(label).last);
  final isLending = name == l10n.myEarnings || name == l10n.myPledges;
  final side = find.text(l10n.modeLend);
  if (isLending && side.evaluate().isNotEmpty) await tap(side);

  if (name == l10n.myLoans) return tapBar(l10n.navLoans);
  if (name == l10n.myEarnings) return tapBar(l10n.navEarnings);
  if (name == l10n.myRequests) return tapBar(l10n.navRequests);
  if (name == l10n.messagesTitle) {
    return tap(find.byTooltip(RegExp('^${l10n.messagesTitle}')));
  }
  if ([l10n.borrowTitle, l10n.lendTitle, l10n.findLoans].contains(name)) {
    await tapBar(l10n.navNew);
    final choice = find.widgetWithText(ListTile, name);
    if (choice.evaluate().isNotEmpty) await tap(choice);
    return;
  }
  if (name != l10n.myPledges) await tapBar(l10n.navProfile);
  await tap(find.text(name));
}

Future<void> agreeToIdCheck(WidgetTester tester) =>
    tapText(tester, AppLocalizationsEn().nidConsent);

Future<void> fill(WidgetTester tester, String label, String value) =>
    tester.enterText(find.widgetWithText(TextFormField, label), value);

Future<void> choose(WidgetTester tester, String label, String option) async {
  await tapText(tester, label);
  await tester.tap(find.text(option).last);
  await tester.pumpAndSettle();
}

bool isEnabled(WidgetTester tester, String button) =>
    tester
        .widget<FilledButton>(find.widgetWithText(FilledButton, button))
        .onPressed !=
    null;

void main() {
  testWidgets('language is chosen first and can be switched', (tester) async {
    await pumpApp(tester, FakeRepository(), language: null);
    await tapText(tester, 'नेपाली');
    expect(find.text('आफ्नो मोबाइल नम्बर राख्नुहोस्'), findsOneWidget);
    await tapText(tester, 'English');
    expect(find.text('Enter your mobile number'), findsOneWidget);
  });

  testWidgets('terms are required, then the OTP signs in', (tester) async {
    final repository = FakeRepository();
    final session = FakeSessionStore();
    await pumpApp(tester, repository, session: session);
    await fill(tester, 'Mobile number', '9812345678');
    expect(isEnabled(tester, 'Continue'), isFalse);

    await tapText(tester, 'I agree to the terms and conditions');
    await tapText(tester, 'Continue');
    expect(find.text('Step 2 of 10'), findsOneWidget);

    // Going back and forth reuses the code that was just sent.
    await tapText(tester, 'Edit');
    await tapText(tester, 'Continue');
    expect(repository.otpRequests, 1);

    await fill(tester, '6-digit code', '000000');
    await tapText(tester, 'Continue');
    expect(find.text('The code is not correct.'), findsOneWidget);

    await fill(tester, '6-digit code', '123456');
    await tapText(tester, 'Continue');
    expect(find.text('Step 3 of 10'), findsOneWidget);
    expect(session.token, 'token');
  });

  testWidgets('invalid mobile number is not sent', (tester) async {
    final repository = FakeRepository();
    await pumpApp(tester, repository);
    await tapText(tester, 'I agree to the terms and conditions');
    await fill(tester, 'Mobile number', '9612345678');
    await tapText(tester, 'Continue');
    expect(
      find.text('Enter a 10-digit number starting with 97 or 98.'),
      findsOneWidget,
    );
    expect(repository.otpRequests, 0);
  });

  testWidgets('personal details are validated and saved', (tester) async {
    final repository = FakeRepository(
      registrationAt(RegistrationStep.personal),
    );
    await pumpApp(tester, repository);
    await tapText(tester, 'Continue');
    expect(find.text('This field is required.'), findsNWidgets(8));

    await fill(tester, 'First name', 'Sita');
    await fill(tester, 'Last name', 'Rai');
    await fill(tester, 'District', 'Kathmandu');
    await fill(tester, 'Municipality', 'Kathmandu');
    await fill(tester, 'Ward number', '10');
    await choose(tester, 'Gender', 'Female');
    await choose(tester, 'Province', 'Bagmati');
    await tapText(tester, 'Date of birth (AD)');
    await tapText(tester, 'OK');
    if (find.text('OK').evaluate().isNotEmpty) await tapText(tester, 'OK');
    await tapText(tester, 'Continue');
    expect(repository.savedPersonal?.province, 'bagmati');
    expect(find.text('Step 4 of 10'), findsOneWidget);
  });

  testWidgets('the front NID photo leads to a pre-filled form', (tester) async {
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.nidUpload)),
    );
    expect(isEnabled(tester, 'Continue'), isFalse);
    await tapText(tester, 'Camera');
    await tapText(tester, 'Continue');
    expect(find.text('Step 5 of 10'), findsOneWidget);
    expect(find.text('123-456-789-0'), findsOneWidget);
    await agreeToIdCheck(tester);
    await tapText(tester, 'Confirm and save');
    expect(find.text('Step 6 of 10'), findsOneWidget);
  });

  testWidgets('the ID check needs consent and explains a mismatch', (
    tester,
  ) async {
    final repository = FakeRepository(
      registrationAt(RegistrationStep.nidConfirm),
    )..nidError = ApiException(400, '{"code": "nid_mismatch"}');
    await pumpApp(tester, repository);
    expect(isEnabled(tester, 'Confirm and save'), isFalse);
    await agreeToIdCheck(tester);
    await tapText(tester, 'Confirm and save');
    expect(repository.nidConsent, isTrue);
    expect(
      find.textContaining('does not match the National ID register'),
      findsOneWidget,
    );
    expect(find.text('Step 5 of 10'), findsOneWidget);
  });

  testWidgets('back goes one step at a time and forward redoes nothing', (
    tester,
  ) async {
    final repository = FakeRepository(registrationAt(RegistrationStep.income));
    await pumpApp(tester, repository);
    for (final step in [6, 5, 4, 3]) {
      await tapText(tester, 'Back');
      expect(find.text('Step $step of 10'), findsOneWidget);
    }
    expect(find.text('Sita'), findsOneWidget);

    await tapText(tester, 'Continue');
    expect(find.text('Step 4 of 10'), findsOneWidget);
    await tapText(tester, 'Continue');
    expect(find.text('Step 5 of 10'), findsOneWidget);
    await agreeToIdCheck(tester);
    await tapText(tester, 'Confirm and save');
    expect(find.text('Step 6 of 10'), findsOneWidget);
    await tapText(tester, 'Continue without a new scan');
    expect(find.text('Step 7 of 10'), findsOneWidget);
    expect(repository.uploadedNid, isNull);
  });

  testWidgets('a replaced NID photo must be confirmed again', (tester) async {
    final repository = FakeRepository(registrationAt(RegistrationStep.income));
    await pumpApp(tester, repository);
    for (var i = 0; i < 3; i++) {
      await tapText(tester, 'Back');
    }
    await tapText(tester, 'Gallery');
    await tapText(tester, 'Continue');
    expect(repository.uploadedNid, isNotNull);
    expect(find.text('Step 5 of 10'), findsOneWidget);
    await agreeToIdCheck(tester);
    await tapText(tester, 'Confirm and save');
    expect(find.text('Start scan'), findsOneWidget);
    expect(find.text('Continue without a new scan'), findsNothing);
  });

  testWidgets('the phone back button also goes back one step', (tester) async {
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.nidUpload)),
    );
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Step 3 of 10'), findsOneWidget);
  });

  testWidgets('back on step 3 asks before signing out', (tester) async {
    final session = FakeSessionStore(token: 't');
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.personal)),
      session: session,
    );
    await tapText(tester, 'Back');
    await tapText(tester, 'Stay');
    expect(session.token, 't');
    await tapText(tester, 'Back');
    await tapText(tester, 'Sign out');
    expect(session.token, isNull);
    expect(find.text('Step 1 of 10'), findsOneWidget);
  });

  testWidgets('steps fit a small phone in Nepali with large text', (
    tester,
  ) async {
    for (final step in RegistrationStep.values) {
      await pumpApp(
        tester,
        FakeRepository(registrationAt(step)),
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      expect(tester.takeException(), isNull, reason: step.key);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('face scan without a camera shows an error', (tester) async {
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.face)),
    );
    await tapText(tester, 'Start scan');
    expect(find.textContaining('camera could not be opened'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
  });

  testWidgets('the scan shows one action after the other', (tester) async {
    for (final (language, size, scale) in [
      ('en', const Size(400, 800), 1.0),
      ('ne', const Size(320, 568), 1.5),
    ]) {
      await pumpApp(tester, FakeRepository(), language: language);
      var closed = 0;
      final context = tester.element(find.byType(Scaffold).first);
      final l10n = AppLocalizations.of(context);
      tester.view.physicalSize = size;
      tester.platformDispatcher.textScaleFactorTestValue = scale;
      Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) =>
              FaceScanView(action: FaceAction.turn, onClose: () => closed++),
        ),
      );
      // The line never stops moving, so it does not settle.
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.faceTurn), findsOneWidget);
      expect(find.text('4. ${l10n.faceHold}'), findsOneWidget);
      expect(find.byIcon(Icons.check), findsNWidgets(2));
      await tester.tap(find.byTooltip(l10n.closeScan));
      expect(closed, 1);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('the code boxes show what is typed, digits only', (tester) async {
    await pumpApp(tester, FakeRepository());
    await tapText(tester, 'Keep these ready');
    expect(find.text('PAN number'), findsOneWidget);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    await fill(tester, 'Mobile number', '9812345678');
    await tapText(tester, 'I agree to the terms and conditions');
    await tapText(tester, 'Continue');
    expect(
      find.text('Enter the code sent to +977 9812345678.'),
      findsOneWidget,
    );
    await fill(tester, '6-digit code', '1a2 34567');
    await tester.pump();
    for (final digit in ['1', '2', '3', '4', '5', '6']) {
      expect(find.text(digit), findsOneWidget);
    }
    expect(find.text('7'), findsNothing);
    await fill(tester, '6-digit code', '12');
    await tapText(tester, 'Continue');
    expect(find.text(AppLocalizationsEn().fieldInvalid), findsOneWidget);
  });

  testWidgets('job fields appear only for salaried users', (tester) async {
    final repository = FakeRepository(registrationAt(RegistrationStep.income));
    await pumpApp(tester, repository);
    await choose(tester, 'How do you earn money?', 'Salary');
    expect(find.text('Designation'), findsOneWidget);
    await choose(tester, 'Salary', 'Agriculture');
    expect(find.text('Designation'), findsNothing);
    await fill(tester, 'Monthly income (NPR)', '20000.50');
    await tapText(tester, 'Continue');
    expect(repository.savedIncome?.monthlyIncome, '20000.50');
    expect(find.text('Step 8 of 10'), findsOneWidget);
  });

  testWidgets('TDS can be uploaded and confirmed', (tester) async {
    await pumpApp(tester, FakeRepository(registrationAt(RegistrationStep.tds)));
    await tapText(tester, 'Camera');
    await tapText(tester, 'Continue');
    expect(find.text('2082/83'), findsOneWidget);
    await tapText(tester, 'Confirm and save');
    expect(find.text('Step 9 of 10'), findsOneWidget);
    expect(find.byIcon(Icons.check_circle), findsNWidgets(6));
  });

  testWidgets('skip TDS, review, edit, submit, skip fingerprint', (
    tester,
  ) async {
    final repository = FakeRepository(registrationAt(RegistrationStep.tds));
    await pumpApp(tester, repository);
    await tapText(tester, 'Skip for now');
    expect(find.text('Skipped'), findsOneWidget);
    expect(find.byIcon(Icons.check_circle), findsNWidgets(5));

    await tester.tap(find.text('Edit').first);
    await tester.pumpAndSettle();
    expect(find.text('Sita'), findsOneWidget);
    await tapText(tester, 'Back');
    expect(find.text('Step 9 of 10'), findsOneWidget);

    expect(isEnabled(tester, 'Submit'), isFalse);
    await tapText(tester, 'I confirm that these details are true and correct');
    await tapText(tester, 'Submit');
    expect(find.text('Step 10 of 10'), findsOneWidget);
    expect(find.text('Back'), findsNothing);
    await tapText(tester, 'Skip for now');
    expect(repository.biometricEnabled, isFalse);
    expect(find.text('Application submitted'), findsOneWidget);
  });

  testWidgets('fingerprint is turned on only after a scan', (tester) async {
    final repository = FakeRepository(
      registrationAt(RegistrationStep.biometric),
    );
    final session = FakeSessionStore(token: 't');
    final biometrics = FakeBiometricAuth(available: false);
    await pumpApp(tester, repository, session: session, biometrics: biometrics);
    await tapText(tester, 'Turn on fingerprint');
    expect(find.textContaining('No fingerprint is set up'), findsOneWidget);
    expect(session.biometric, isFalse);

    biometrics.available = true;
    await tapText(tester, 'Turn on fingerprint');
    expect(session.biometric, isTrue);
    expect(find.text('Application submitted'), findsOneWidget);
  });

  testWidgets('a locked app opens only with the fingerprint', (tester) async {
    final biometrics = FakeBiometricAuth(succeeds: false);
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.done)),
      session: FakeSessionStore(token: 't', biometric: true),
      biometrics: biometrics,
    );
    await tapText(tester, 'Unlock');
    expect(find.text('Application submitted'), findsNothing);
    biometrics.succeeds = true;
    await tapText(tester, 'Unlock');
    expect(find.text('Application submitted'), findsOneWidget);
  });

  testWidgets('leaving the lock screen by phone signs out', (tester) async {
    final session = FakeSessionStore(token: 't', biometric: true);
    await pumpApp(
      tester,
      FakeRepository(registrationAt(RegistrationStep.done)),
      session: session,
    );
    await tapText(tester, 'Sign in with mobile number');
    expect(session.token, isNull);
    expect(find.text('Enter your mobile number'), findsOneWidget);
  });

  test('both languages have the same strings', () {
    Set<String> keys(String language) {
      final file = File('lib/l10n/app_$language.arb').readAsStringSync();
      final json = jsonDecode(file) as Map<String, dynamic>;
      return json.keys.where((key) => !key.startsWith('@')).toSet();
    }

    expect(keys('ne'), keys('en'));
  });
}
