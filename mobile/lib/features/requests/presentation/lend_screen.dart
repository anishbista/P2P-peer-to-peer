import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/step_form.dart';
import '../data/requests_repository.dart';
import '../domain/requests.dart';
import 'labels.dart';
import 'request_screen.dart';
import 'requests_page.dart';

/// Ask to lend: a plan, not a payment.
class LendScreen extends ConsumerStatefulWidget {
  const LendScreen({super.key});

  @override
  ConsumerState<LendScreen> createState() => _LendScreenState();
}

class _LendScreenState extends ConsumerState<LendScreen> {
  final _amount = TextEditingController();
  final _months = TextEditingController();
  String? _grade;
  bool _consent = false;

  @override
  void dispose() {
    _amount.dispose();
    _months.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final draft = LendDraft(
      amount: _amount.text.trim(),
      lowestGrade: _grade!,
      longestTermMonths: int.parse(_months.text),
      consent: _consent,
    );
    final request = await ref
        .read(requestsActionsProvider)
        .send((repository) => repository.askToLend(draft));
    if (mounted) await replacePage(context, RequestScreen(request: request));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(lendLimitsProvider),
        icon: Icons.north_east,
        title: l10n.lendTitle,
        onRetry: () => ref.invalidate(lendLimitsProvider),
        data: (limits) => _form(l10n, limits),
      ),
    );
  }

  Widget _form(AppLocalizations l10n, LendLimits limits) {
    final months = l10n.monthsRange(limits.minTermMonths, limits.maxTermMonths);
    final amountHelp = l10n.lendAmountHelp(
      formatRoundMoney(limits.minAmount),
      formatRoundMoney(limits.maxAmount),
    );
    return StepForm(
      icon: Icons.north_east,
      title: l10n.lendTitle,
      help: l10n.lendHelp,
      submitLabel: l10n.sendRequest,
      onSubmit: _consent ? _send : null,
      children: [
        Notice(l10n.lendNoMoney, icon: Icons.info_outline),
        AppTextField(
          controller: _amount,
          label: l10n.amountLabel,
          helper: amountHelp,
          icon: Icons.payments_outlined,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          // More than the maximum may be sent: the server declines it and
          // says why.
          validator: (l10n, value) {
            final amount = toPaisa(value);
            if (amount == null) return l10n.fieldInvalid;
            return amount < toPaisa(limits.minAmount)! ? amountHelp : null;
          },
        ),
        AppDropdown(
          label: l10n.lowestGrade,
          icon: Icons.grade_outlined,
          value: _grade,
          options: gradeOptions(l10n),
          onChanged: (value) => _grade = value,
        ),
        AppTextField(
          controller: _months,
          label: l10n.longestLoan,
          helper: months,
          icon: Icons.date_range_outlined,
          digitsOnly: true,
          maxLength: 3,
          validator: (_, value) {
            final count = int.parse(value);
            return count < limits.minTermMonths || count > limits.maxTermMonths
                ? months
                : null;
          },
        ),
        Notice(
          l10n.lendRisk,
          icon: Icons.warning_amber,
          color: AppColors.warning,
          soft: AppColors.warningSoft,
        ),
        CheckboxListTile(
          value: _consent,
          onChanged: (value) => setState(() => _consent = value!),
          title: Text(l10n.lendConsent),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
      ],
    );
  }
}
