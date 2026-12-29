import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/device/pdf_viewer.dart';
import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/code_field.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../payment_account/presentation/before_payment.dart';
import '../../registration/presentation/error_text.dart';
import '../../registration/presentation/step_form.dart';
import '../../requests/domain/requests.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/agreements_repository.dart';
import '../domain/agreement.dart';

/// On the page of a request or a pledge whose loan has an agreement.
class AgreementButton extends StatelessWidget {
  const AgreementButton({
    super.key,
    required this.id,
    required this.stage,
    required this.onReturn,
  });

  final String id;
  final BorrowStatus stage;

  /// A signature can have moved the loan.
  final VoidCallback onReturn;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    Future<void> open() async {
      await openPage(context, AgreementScreen(id: id));
      if (context.mounted) onReturn();
    }

    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: stage == BorrowStatus.signing
          ? FilledButton(onPressed: open, child: Text(l10n.readAndSign))
          : OutlinedButton(onPressed: open, child: Text(l10n.seeAgreement)),
    );
  }
}

/// Read the agreement, sign it, and see who else has.
class AgreementScreen extends ConsumerStatefulWidget {
  const AgreementScreen({super.key, required this.id});
  final String id;

  @override
  ConsumerState<AgreementScreen> createState() => _AgreementScreenState();
}

class _AgreementScreenState extends ConsumerState<AgreementScreen> {
  static const _resendSeconds = 60;

  final _code = TextEditingController();

  /// Newer than what was loaded when the page opened.
  Agreement? _signed;
  bool _wasShown = false;
  bool _agrees = false;
  bool _codeSent = false;

  /// Until the server sends another code.
  int _secondsLeft = 0;
  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    _code.dispose();
    super.dispose();
  }

  void _countDown() {
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
      setState(() => _secondsLeft--);
      if (_secondsLeft == 0) timer.cancel();
    });
    setState(() => _secondsLeft = _resendSeconds);
  }

  Future<void> _sendCode() async {
    final all = ref.read(agreementActionsProvider);
    try {
      await all.sendCode(widget.id);
    } on ApiException catch (error) {
      if (error.code == 'otp_too_soon' && mounted) _countDown();
      // Only a borrower without a fee: nothing asked for the account before.
      if (error.code != 'payment_account_needed' || !mounted) rethrow;
      if (await addAccount(context) == null) rethrow;
      await all.sendCode(widget.id);
    }
    if (!mounted) return;
    _countDown();
    setState(() => _codeSent = true);
  }

  Future<void> _sign(Agreement agreement) async {
    final signed = await ref
        .read(agreementActionsProvider)
        .sign(agreement, _code.text);
    if (mounted) setState(() => _signed = signed);
  }

  Future<void> _read() => openPage(
    context,
    AgreementFileScreen(
      id: widget.id,
      onShown: () {
        if (mounted) setState(() => _wasShown = true);
      },
    ),
  );

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final provider = agreementProvider(widget.id);
    if (_signed case final agreement?) {
      return RequestsPage(body: _overview(l10n, agreement));
    }
    return RequestsPage(
      body: Loaded(
        value: ref.watch(provider),
        icon: Icons.draw_outlined,
        title: l10n.agreementTitle,
        onRetry: () => ref.invalidate(provider),
        data: (agreement) => agreement.canSign
            ? _form(l10n, agreement)
            : _overview(l10n, agreement),
      ),
    );
  }

  String _sendLabel(AppLocalizations l10n, String label) =>
      _secondsLeft > 0 ? l10n.otpResendIn(_secondsLeft) : label;

  Future<void> Function()? get _sendWhenOver =>
      _secondsLeft > 0 ? null : _sendCode;

  Widget _form(AppLocalizations l10n, Agreement agreement) => StepForm(
    icon: Icons.draw_outlined,
    title: l10n.agreementTitle,
    help: l10n.agreementHelp,
    submitLabel: _codeSent
        ? l10n.signButton
        : _sendLabel(l10n, l10n.sendSigningCode),
    onSubmit: !_agrees
        ? null
        : _codeSent
        ? () => _sign(agreement)
        : _sendWhenOver,
    secondaryLabel: _codeSent ? _sendLabel(l10n, l10n.sendAnotherCode) : null,
    onSecondary: _sendWhenOver,
    children: [
      _details(l10n, agreement),
      if (agreement.myNumber > 0)
        Notice(
          l10n.pledgeRisk,
          icon: Icons.warning_amber,
          color: AppColors.danger,
          soft: AppColors.dangerSoft,
        ),
      _readButton(l10n),
      CheckboxListTile(
        value: _agrees,
        onChanged: _wasShown
            ? (value) => setState(() => _agrees = value!)
            : null,
        title: Text(l10n.haveRead),
        subtitle: _wasShown ? null : Text(l10n.openItFirst),
        controlAffinity: ListTileControlAffinity.leading,
        contentPadding: EdgeInsets.zero,
      ),
      if (_codeSent) ...[
        Notice(l10n.codeSentHelp, icon: Icons.sms_outlined),
        CodeField(controller: _code),
      ],
    ],
  );

  /// Nothing to sign: it is done, over, or not ready.
  Widget _overview(AppLocalizations l10n, Agreement agreement) {
    final problem = agreement.problem;
    return SheetPage(
      hero: PageHeading(
        icon: agreement.signedOn == null ? Icons.draw_outlined : Icons.check,
        title: l10n.agreementTitle,
        help: switch (agreement) {
          Agreement(stage: BorrowStatus.signing, signedOn: _?) =>
            l10n.agreementSignedHelp,
          Agreement(stage: BorrowStatus.signing) => null,
          Agreement(stage: BorrowStatus.funding || BorrowStatus.paidOut) =>
            l10n.agreementDoneHelp,
          _ => l10n.agreementOverHelp,
        },
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (problem != null)
            Notice(
              codeText(l10n, problem.code) ?? problem.text,
              icon: Icons.info_outline,
              color: AppColors.warning,
              soft: AppColors.warningSoft,
            ),
          _details(l10n, agreement),
          if (agreement.isReady)
            _readButton(l10n)
          else
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpacing.s4),
              child: FilledButton(
                onPressed: () => ref.invalidate(agreementProvider(widget.id)),
                child: Text(l10n.retryButton),
              ),
            ),
          FormSection(l10n.whoSigned),
          _signers(l10n, agreement),
        ],
      ),
    );
  }

  Widget _readButton(AppLocalizations l10n) => Padding(
    padding: const EdgeInsets.only(bottom: AppSpacing.s4),
    child: OutlinedButton.icon(
      onPressed: _read,
      icon: const Icon(Icons.description_outlined),
      label: Text(l10n.readAgreement),
    ),
  );

  Widget _details(AppLocalizations l10n, Agreement agreement) => DetailCard([
    (l10n.borrowerLabel, agreement.firstName),
    (l10n.loanAmount, formatMoney(agreement.amount)),
    (l10n.youAre, _name(l10n, agreement.myNumber)),
    if (agreement.me.amount case final share?)
      (l10n.yourShare, formatMoney(share)),
    if (agreement.stage == BorrowStatus.signing)
      (l10n.signUntil, bothDates(context, agreement.signUntil)),
  ]);

  String _name(AppLocalizations l10n, int number) =>
      number == 0 ? l10n.theBorrower : l10n.lenderNumber(number);

  Widget _signers(AppLocalizations l10n, Agreement agreement) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (final (index, signer) in agreement.signers.indexed) ...[
              if (index > 0) const SizedBox(height: AppSpacing.s3),
              // The badge moves below a long name on a small screen.
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: AppSpacing.s3,
                runSpacing: AppSpacing.s1,
                children: [
                  Text(
                    signer.isMe
                        ? l10n.signerIsYou(_name(l10n, signer.number))
                        : _name(l10n, signer.number),
                    style: text.bodyLarge,
                  ),
                  signer.signedOn == null
                      ? StatusBadge(AppStatus.pending, label: l10n.notSigned)
                      : StatusBadge(AppStatus.completed, label: l10n.signed),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// The exact file that everyone signs.
class AgreementFileScreen extends ConsumerWidget {
  const AgreementFileScreen({
    super.key,
    required this.id,
    required this.onShown,
  });

  final String id;
  final VoidCallback onShown;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final provider = agreementFileProvider(id);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(provider),
        icon: Icons.description_outlined,
        title: AppLocalizations.of(context).agreementTitle,
        onRetry: () => ref.invalidate(provider),
        data: (bytes) => ref.watch(pdfViewerProvider)(bytes, onShown),
      ),
    );
  }
}
