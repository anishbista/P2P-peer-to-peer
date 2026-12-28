import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/step_form.dart';
import '../data/requests_repository.dart';
import '../domain/requests.dart';
import 'labels.dart';
import 'my_requests_screen.dart';
import 'request_screen.dart';
import 'requests_page.dart';

/// Ask to borrow: the form, then what it costs, then the answer.
class BorrowScreen extends ConsumerStatefulWidget {
  const BorrowScreen({super.key});

  @override
  ConsumerState<BorrowScreen> createState() => _BorrowScreenState();
}

class _BorrowScreenState extends ConsumerState<BorrowScreen> {
  final _amount = TextEditingController();
  String? _months;
  String? _purpose;
  bool _consent = false;

  /// Set while the cost is on screen.
  LoanPreview? _preview;

  @override
  void dispose() {
    _amount.dispose();
    super.dispose();
  }

  BorrowDraft get _draft => BorrowDraft(
    amount: _amount.text.trim(),
    termMonths: int.parse(_months!),
    purpose: _purpose!,
    consent: _consent,
  );

  Future<void> _showCost() async {
    final preview = await ref.read(requestsActionsProvider).preview(_draft);
    if (mounted) setState(() => _preview = preview);
  }

  Future<void> _send() async {
    final request = await ref
        .read(requestsActionsProvider)
        .send((repository) => repository.askToBorrow(_draft));
    if (mounted) await replacePage(context, RequestScreen(request: request));
  }

  void _backToForm() => setState(() => _preview = null);

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final preview = _preview;
    if (preview != null) {
      return PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) _backToForm();
        },
        child: RequestsPage(body: _cost(l10n, preview)),
      );
    }
    return RequestsPage(
      body: Loaded(
        value: ref.watch(borrowLimitsProvider),
        icon: Icons.south_west,
        title: l10n.borrowTitle,
        onRetry: () => ref.invalidate(borrowLimitsProvider),
        data: (limits) => _form(l10n, limits),
      ),
    );
  }

  Widget _form(AppLocalizations l10n, BorrowLimits limits) {
    final min = toPaisa(limits.minAmount)!, max = toPaisa(limits.maxAmount)!;
    if (!limits.canAsk || max < min) {
      return SheetPage(
        hero: PageHeading(icon: Icons.south_west, title: l10n.borrowTitle),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Notice(
              limits.canAsk ? l10n.noRoomToBorrow : l10n.errorTooManyRequests,
              icon: Icons.info_outline,
            ),
            FilledButton(
              onPressed: () => replacePage(context, const MyRequestsScreen()),
              child: Text(l10n.seeMyRequests),
            ),
          ],
        ),
      );
    }
    final range = l10n.amountRange(
      formatRoundMoney(limits.minAmount),
      formatRoundMoney(limits.maxAmount),
    );
    return StepForm(
      key: const ValueKey('form'),
      icon: Icons.south_west,
      title: l10n.borrowTitle,
      help: l10n.borrowHelp,
      submitLabel: l10n.seeCost,
      onSubmit: _consent ? _showCost : null,
      children: [
        AppTextField(
          controller: _amount,
          label: l10n.amountLabel,
          helper: range,
          icon: Icons.payments_outlined,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          validator: (l10n, value) {
            final amount = toPaisa(value);
            if (amount == null) return l10n.fieldInvalid;
            return amount < min || amount > max ? range : null;
          },
        ),
        AppDropdown(
          label: l10n.monthsLabel,
          icon: Icons.date_range_outlined,
          value: _months,
          options: monthOptions(
            l10n,
            limits.minTermMonths,
            limits.maxTermMonths,
          ),
          onChanged: (value) => _months = value,
        ),
        AppDropdown(
          label: l10n.purposeLabel,
          helper: l10n.purposeHelp,
          icon: Icons.edit_note,
          value: _purpose,
          options: purposeOptions(l10n),
          onChanged: (value) => _purpose = value,
        ),
        CheckboxListTile(
          value: _consent,
          onChanged: (value) => setState(() => _consent = value!),
          title: Text(l10n.borrowConsent),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
      ],
    );
  }

  Widget _cost(AppLocalizations l10n, LoanPreview preview) => StepForm(
    key: const ValueKey('cost'),
    icon: Icons.calculate_outlined,
    title: l10n.previewTitle,
    help: l10n.previewHelp,
    submitLabel: l10n.sendRequest,
    onSubmit: _send,
    secondaryLabel: l10n.changeRequest,
    onSecondary: () async => _backToForm(),
    children: [
      Card(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s5),
          child: Column(
            children: [
              Text(l10n.monthlyPayment),
              Text(
                formatMoney(preview.monthlyAmount),
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.headlineMedium,
              ),
            ],
          ),
        ),
      ),
      DetailCard([
        (l10n.loanAmount, formatMoney(preview.amount)),
        (l10n.loanLength, l10n.monthsCount(preview.termMonths)),
        (l10n.yearlyRate, formatPercent(preview.ratePct)),
        (l10n.totalInterest, formatMoney(preview.totalInterest)),
        (l10n.platformFee, formatMoney(preview.fee)),
      ]),
      Notice('${l10n.rateNote} ${l10n.feeNote}', icon: Icons.info_outline),
      Notice(l10n.lendersSee, icon: Icons.visibility_outlined),
    ],
  );
}
