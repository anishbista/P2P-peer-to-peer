import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/payment_account_repository.dart';
import '../domain/payment_account.dart';
import 'payment_account_screen.dart';

/// Opens the form. Null: the person went back without saving.
Future<PaymentAccount?> addAccount(BuildContext context) =>
    Navigator.of(context).push<PaymentAccount>(
      MaterialPageRoute(
        builder: (_) => const PaymentAccountScreen(forPayment: true),
      ),
    );

/// Before every payment: asks for the bank account if there is none yet, and
/// then whether to pay from it. An error goes to the caller.
Future<bool> confirmPayment(
  BuildContext context,
  WidgetRef ref, {
  required String title,
  required String body,
  required String yes,
}) async {
  final mine = await ref.read(paymentAccountActionsProvider).mine();
  if (!context.mounted) return false;
  final account = mine.account ?? await addAccount(context);
  if (account == null || !context.mounted) return false;
  final l10n = AppLocalizations.of(context);
  final from = l10n.payFrom(account.provider, account.ending);
  return confirm(
    context,
    title: title,
    body: '$body\n\n$from',
    no: l10n.keepLooking,
    yes: yes,
  );
}
