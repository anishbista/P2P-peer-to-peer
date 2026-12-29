import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:p2p_mobile/features/registration/domain/registration.dart';

import '../registration/fakes.dart';
import '../registration/registration_flow_test.dart'
    show fill, openFromHome, pumpApp, tapText;

const phone = '+9779812345678';

FakeSessionStore savedAccount({bool biometric = false}) =>
    FakeSessionStore(token: 't', loginPhone: phone, biometric: biometric);

void main() {
  testWidgets('approval leads to creating a password, then home', (
    tester,
  ) async {
    final repository = FakeRepository(registrationAt(RegistrationStep.done));
    final session = FakeSessionStore(token: 't');
    await pumpApp(tester, repository, session: session);
    expect(find.text('Application submitted'), findsOneWidget);

    repository.current = approved();
    await tapText(tester, 'Check again');
    expect(find.text('Create a password'), findsOneWidget);

    await fill(tester, 'New password', 'short');
    await fill(tester, 'Type the new password again', 'other');
    await tapText(tester, 'Save password');
    expect(find.textContaining('too easy to guess'), findsOneWidget);
    expect(find.text('The passwords do not match.'), findsOneWidget);

    await fill(tester, 'New password', 'mountain-7-tea');
    await fill(tester, 'Type the new password again', 'mountain-7-tea');
    await tapText(tester, 'Save password');
    expect(find.text('Good morning, Sita'), findsOneWidget);
    expect(repository.password, 'mountain-7-tea');
    expect(session.token, 'new-token');
    expect(session.loginPhone, phone);
  });

  testWidgets('a rejected user sees the reason and can correct details', (
    tester,
  ) async {
    await pumpApp(
      tester,
      FakeRepository(
        registrationAt(
          RegistrationStep.done,
          status: RegistrationStatus.rejected,
          rejectionReason: 'Photo is blurred',
        ),
      ),
    );
    expect(find.text('Reason: Photo is blurred'), findsOneWidget);
    await tapText(tester, 'Correct my details');
    expect(find.text('Step 9 of 10'), findsOneWidget);
  });

  testWidgets('a saved account opens only with the right password', (
    tester,
  ) async {
    final repository = FakeRepository(approved(hasPassword: true));
    await pumpApp(tester, repository, session: savedAccount());
    expect(find.text('Good morning, Sita'), findsNothing);
    expect(find.text('Log in with fingerprint'), findsNothing);

    await fill(tester, 'Password', 'wrong');
    await tester.tap(find.widgetWithText(FilledButton, 'Log in'));
    await tester.pumpAndSettle();
    expect(find.textContaining('password is not correct'), findsOneWidget);
    await fill(tester, 'Password', repository.password);
    await tester.tap(find.widgetWithText(FilledButton, 'Log in'));
    await tester.pumpAndSettle();
    expect(repository.loginPhone, phone);
    expect(find.text('Good morning, Sita'), findsOneWidget);
  });

  testWidgets('fingerprint opens a saved account; a wrong one does not', (
    tester,
  ) async {
    final biometrics = FakeBiometricAuth(succeeds: false);
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true)),
      session: savedAccount(biometric: true),
      biometrics: biometrics,
    );
    await tapText(tester, 'Log in with fingerprint');
    expect(find.textContaining('not recognized'), findsOneWidget);
    biometrics.succeeds = true;
    await tapText(tester, 'Log in with fingerprint');
    expect(find.text('Good morning, Sita'), findsOneWidget);
  });

  testWidgets('turn on fingerprint, log out, log in with it', (tester) async {
    final session = savedAccount();
    final repository = FakeRepository(approved(hasPassword: true));
    await pumpApp(tester, repository, session: session);
    await fill(tester, 'Password', repository.password);
    await tester.tap(find.widgetWithText(FilledButton, 'Log in'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Profile').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Switch));
    await tester.pumpAndSettle();
    expect(session.biometric, isTrue);

    await openFromHome(tester, 'Log out');
    expect(find.text('Good morning, Sita'), findsNothing);
    await tapText(tester, 'Log in with fingerprint');
    expect(find.text('Good morning, Sita'), findsOneWidget);
  });

  testWidgets('log in on a new phone with number and password', (tester) async {
    final repository = FakeRepository();
    final session = FakeSessionStore();
    await pumpApp(tester, repository, session: session);
    await tapText(tester, 'Already approved? Log in with password');
    await fill(tester, 'Mobile number', '9812345678');
    await fill(tester, 'Password', repository.password);
    await tester.tap(find.widgetWithText(FilledButton, 'Log in'));
    await tester.pumpAndSettle();
    expect(find.text('Good morning, Sita'), findsOneWidget);
    expect(session.loginPhone, phone);
  });

  testWidgets('forgotten password is reset with a code', (tester) async {
    final repository = FakeRepository(approved(hasPassword: true));
    await pumpApp(tester, repository, session: savedAccount());
    await tapText(tester, 'Forgot password?');
    await tapText(tester, 'Send code');
    expect(repository.forgotPhone, phone);
    await fill(tester, '6-digit code', '123456');
    await fill(tester, 'New password', 'mountain-7-tea');
    await fill(tester, 'Type the new password again', 'mountain-7-tea');
    await tapText(tester, 'Save and log in');
    expect(find.text('Good morning, Sita'), findsOneWidget);
    expect(repository.password, 'mountain-7-tea');
  });

  testWidgets('changing the password needs the current one', (tester) async {
    final repository = FakeRepository(approved(hasPassword: true));
    await pumpApp(tester, repository, session: FakeSessionStore(token: 't'));
    await openFromHome(tester, 'Change password');
    await fill(tester, 'Current password', 'nope');
    await fill(tester, 'New password', 'mountain-7-tea');
    await fill(tester, 'Type the new password again', 'mountain-7-tea');
    await tapText(tester, 'Save password');
    expect(find.textContaining('current password is not'), findsOneWidget);
    await fill(tester, 'Current password', 'himal-river-42');
    await tapText(tester, 'Save password');
    expect(find.text('Change password'), findsOneWidget); // the profile again
    expect(repository.password, 'mountain-7-tea');
  });

  testWidgets('another number removes the account from the phone', (
    tester,
  ) async {
    final session = savedAccount(biometric: true);
    await pumpApp(
      tester,
      FakeRepository(approved(hasPassword: true)),
      session: session,
    );
    await tapText(tester, 'Use another number');
    expect(find.text('Enter your mobile number'), findsOneWidget);
    expect([session.token, session.loginPhone], [null, null]);
    expect(session.biometric, isFalse);
  });

  testWidgets('screens fit a small phone in Nepali with large text', (
    tester,
  ) async {
    for (final (registration, session) in [
      (approved(), FakeSessionStore(token: 't')),
      (approved(hasPassword: true), FakeSessionStore(token: 't')),
      (approved(hasPassword: true), savedAccount(biometric: true)),
    ]) {
      await pumpApp(
        tester,
        FakeRepository(registration),
        session: session,
        language: 'ne',
        size: const Size(320, 568),
        textScale: 1.5,
      );
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });
}
