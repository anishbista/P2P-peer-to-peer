// Runs the whole registration on a device against a running Django server
// (debug mode, so the OTP is 123456). The front camera, secure storage and
// network are real; only the document photo picker is replaced.
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:p2p_mobile/core/device/photo_picker.dart';
import 'package:p2p_mobile/core/localization/locale_controller.dart';
import 'package:p2p_mobile/core/storage/session_store.dart';
import 'package:p2p_mobile/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _TestPhotoPicker implements PhotoPicker {
  /// A 1x1 PNG.
  static const _png =
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';

  @override
  Future<String?> pick({required bool fromCamera}) async {
    final file = File('${Directory.systemTemp.path}/document.png');
    await file.writeAsBytes(base64Decode(_png));
    return file.path;
  }
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('registers a new user', (tester) async {
    Future<void> waitFor(Finder finder, {int seconds = 20}) async {
      final end = DateTime.now().add(Duration(seconds: seconds));
      while (finder.evaluate().isEmpty) {
        if (DateTime.now().isAfter(end)) fail('Timed out: $finder');
        await tester.pump(const Duration(milliseconds: 100));
      }
      await tester.pump(const Duration(milliseconds: 400));
    }

    Future<void> tap(Finder finder) async {
      // Close the keyboard first, or it can slide over the target mid-tap.
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pump(const Duration(milliseconds: 800));
      await tester.ensureVisible(finder);
      await tester.pump(const Duration(milliseconds: 300));
      await tester.tap(finder);
      await tester.pump(const Duration(milliseconds: 600));
    }

    Future<void> fill(String label, String value) async {
      final field = find.widgetWithText(TextFormField, label);
      await tester.ensureVisible(field);
      await tester.enterText(field, value);
      await tester.pump();
    }

    Future<void> choose(String label, String option) async {
      await tap(find.text(label));
      await tap(find.text(option).last);
    }

    final preferences = await SharedPreferences.getInstance();
    await preferences.clear();
    await const SessionStore().clear();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(preferences),
          photoPickerProvider.overrideWithValue(_TestPhotoPicker()),
        ],
        child: const P2PApp(),
      ),
    );

    await waitFor(find.text('English'));
    await tap(find.text('English'));
    await waitFor(find.text('Step 1 of 10'));
    final number = Random().nextInt(100000000).toString().padLeft(8, '0');
    await fill('Mobile number', '98$number');
    await tap(find.text('I agree to the terms and conditions'));
    await tap(find.text('Continue'));

    await waitFor(find.text('Step 2 of 10'));
    await fill('6-digit code', '123456');
    await tap(find.text('Continue'));

    await waitFor(find.text('Step 3 of 10'));
    await fill('First name', 'Sita');
    await fill('Last name', 'Rai');
    await tap(find.text('Date of birth (AD)'));
    await tap(find.text('OK'));
    await choose('Gender', 'Female');
    await choose('Province', 'Bagmati');
    await fill('District', 'Kathmandu');
    await fill('Municipality', 'Kathmandu');
    await fill('Ward number', '10');
    await tap(find.text('Continue'));

    await waitFor(find.text('Step 4 of 10'));
    await tap(find.text('Camera'));
    await tap(find.text('Continue'));

    await waitFor(find.text('Step 5 of 10'));
    expect(find.text('Sita Rai'), findsOneWidget);
    await tap(find.textContaining('compared with the National ID register'));
    await tap(find.text('Confirm and save'));

    await waitFor(find.text('Step 6 of 10'));
    await tap(find.text('Start scan'));
    await waitFor(find.text('Step 7 of 10'), seconds: 60);

    await choose('How do you earn money?', 'Salary');
    await fill('Organization or business name', 'Acme Nepal');
    await fill('Designation', 'Engineer');
    await choose('Job type', 'Permanent');
    await fill('Monthly income (NPR)', '80000');
    await fill('PAN number', '301234567');
    await tap(find.text('Continue'));

    await waitFor(find.text('Step 8 of 10'));
    await tap(find.text('Camera'));
    await tap(find.text('Continue'));
    await waitFor(find.text('Confirm and save'));
    await tap(find.text('Confirm and save'));

    await waitFor(find.text('Step 9 of 10'));
    expect(find.byIcon(Icons.check_circle), findsNWidgets(6));
    await tap(find.text('I confirm that these details are true and correct'));
    await tap(find.text('Submit'));

    await waitFor(find.text('Step 10 of 10'));
    await tap(find.text('Skip for now'));
    await waitFor(find.text('Application submitted'));
    expect(await const SessionStore().readToken(), isNotNull);
  });
}
