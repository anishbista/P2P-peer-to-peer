import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/step_form.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/payment_account_repository.dart';
import '../domain/payment_account.dart';

const _icon = Icons.account_balance_outlined;

/// The bank account of this person: see it, add it, or use another one.
class PaymentAccountScreen extends ConsumerStatefulWidget {
  const PaymentAccountScreen({super.key, this.forPayment = false});

  /// Opened on the way to a payment: closes with the account once it is saved.
  final bool forPayment;

  @override
  ConsumerState<PaymentAccountScreen> createState() =>
      _PaymentAccountScreenState();
}

class _PaymentAccountScreenState extends ConsumerState<PaymentAccountScreen> {
  // The server checks the same limits.
  static const _shortest = 8;
  static const _longest = 20;

  final _number = TextEditingController();
  String? _bank;
  bool _agrees = false;
  bool _changing = false;

  @override
  void dispose() {
    _number.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final mine = await ref
        .read(paymentAccountActionsProvider)
        .add(_bank!, _number.text);
    if (!mounted) return;
    if (widget.forPayment) {
      Navigator.of(context).pop(mine.account);
      return;
    }
    _number.clear();
    setState(() {
      _bank = null;
      _agrees = false;
      _changing = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(paymentAccountProvider),
        icon: _icon,
        title: l10n.bankAccountTitle,
        onRetry: () => ref.invalidate(paymentAccountProvider),
        data: (mine) => switch (mine.account) {
          final account? when !_changing && !widget.forPayment => _overview(
            l10n,
            account,
          ),
          _ => _form(l10n, mine),
        },
      ),
    );
  }

  Widget _overview(AppLocalizations l10n, PaymentAccount account) => SheetPage(
    hero: PageHeading(
      icon: _icon,
      title: l10n.bankAccountTitle,
      help: l10n.bankAccountHelp,
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        DetailCard([
          (l10n.bankLabel, account.provider),
          (l10n.accountNumber, l10n.accountEnding(account.ending)),
          (l10n.accountHolder, account.holder),
        ]),
        OutlinedButton(
          onPressed: () => setState(() => _changing = true),
          child: Text(l10n.changeBankAccount, textAlign: TextAlign.center),
        ),
      ],
    ),
  );

  Widget _form(AppLocalizations l10n, MyPaymentAccount mine) => StepForm(
    icon: _icon,
    title: l10n.bankAccountTitle,
    help: widget.forPayment ? l10n.bankAccountFirst : l10n.bankAccountHelp,
    submitLabel: widget.forPayment
        ? l10n.saveAndContinue
        : l10n.saveBankAccount,
    onSubmit: _agrees ? _save : null,
    secondaryLabel: _changing ? l10n.keepBankAccount : null,
    onSecondary: () async => setState(() => _changing = false),
    children: [
      AppDropdown(
        label: l10n.bankLabel,
        icon: _icon,
        value: _bank,
        options: mine.banks,
        onChanged: (value) => _bank = value,
      ),
      AppTextField(
        controller: _number,
        label: l10n.accountNumber,
        icon: Icons.tag,
        digitsOnly: true,
        maxLength: _longest,
        validator: (l10n, value) =>
            value.length < _shortest ? l10n.errorAccountNumber : null,
      ),
      DetailCard([(l10n.accountHolder, mine.holder)]),
      Padding(
        padding: const EdgeInsets.only(bottom: AppSpacing.s4),
        child: Text(
          l10n.accountHolderHelp,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ),
      CheckboxListTile(
        value: _agrees,
        onChanged: (value) => setState(() => _agrees = value!),
        title: Text(l10n.bankAccountConsent),
        controlAffinity: ListTileControlAffinity.leading,
        contentPadding: EdgeInsets.zero,
      ),
    ],
  );
}
