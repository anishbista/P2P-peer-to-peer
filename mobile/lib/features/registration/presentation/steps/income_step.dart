import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/widgets/form_fields.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class IncomeStep extends ConsumerStatefulWidget {
  const IncomeStep({super.key, required this.initial});
  final IncomeDetails? initial;

  @override
  ConsumerState<IncomeStep> createState() => _IncomeStepState();
}

class _IncomeStepState extends ConsumerState<IncomeStep> {
  late final _organization = TextEditingController(
    text: widget.initial?.organization,
  );
  late final _designation = TextEditingController(
    text: widget.initial?.designation,
  );
  late final _years = TextEditingController(
    text: widget.initial?.yearsOfService?.toString(),
  );
  late final _monthlyIncome = TextEditingController(
    text: widget.initial?.monthlyIncome,
  );
  late final _otherIncome = TextEditingController(
    text: widget.initial?.otherIncome,
  );
  late final _pan = TextEditingController(text: widget.initial?.pan);
  late String? _source = widget.initial?.source;
  late String? _employmentType = widget.initial?.employmentType;

  bool get _isSalaried => _source == IncomeDetails.salary;

  @override
  void dispose() {
    for (final controller in [
      _organization,
      _designation,
      _years,
      _monthlyIncome,
      _otherIncome,
      _pan,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _save() {
    final otherIncome = _otherIncome.text.trim();
    final details = IncomeDetails(
      source: _source!,
      organization: _organization.text.trim(),
      // Job fields are hidden for non-salaried users, so never send stale text.
      designation: _isSalaried ? _designation.text.trim() : '',
      employmentType: _isSalaried ? _employmentType! : '',
      yearsOfService: _isSalaried ? int.tryParse(_years.text) : null,
      monthlyIncome: _monthlyIncome.text.trim(),
      otherIncome: otherIncome.isEmpty ? null : otherIncome,
      pan: _pan.text,
    );
    return ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.saveIncome(details));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    const money = TextInputType.numberWithOptions(decimal: true);
    return StepForm(
      icon: stepIcon(RegistrationStep.income),
      title: l10n.stepIncome,
      submitLabel: l10n.continueButton,
      onSubmit: _save,
      children: [
        FormSection(l10n.sectionWork),
        AppDropdown(
          label: l10n.incomeSource,
          icon: Icons.payments_outlined,
          value: _source,
          options: incomeSourceOptions(l10n),
          onChanged: (value) => setState(() => _source = value),
        ),
        AppTextField(
          controller: _organization,
          label: l10n.organization,
          icon: Icons.business,
          required: _isSalaried,
          maxLength: 150,
        ),
        if (_isSalaried) ...[
          AppTextField(
            controller: _designation,
            label: l10n.designation,
            icon: Icons.work_outline,
            maxLength: 100,
          ),
          AppDropdown(
            label: l10n.employmentType,
            icon: Icons.assignment_ind_outlined,
            value: _employmentType,
            options: employmentTypeOptions(l10n),
            onChanged: (value) => _employmentType = value,
          ),
          AppTextField(
            controller: _years,
            label: l10n.yearsOfService,
            icon: Icons.timelapse,
            required: false,
            digitsOnly: true,
            maxLength: 2,
          ),
        ],
        FormSection(l10n.sectionIncome),
        AppTextField(
          controller: _monthlyIncome,
          label: l10n.monthlyIncome,
          icon: Icons.account_balance_wallet_outlined,
          keyboardType: money,
          validator: validateMoney,
        ),
        AppTextField(
          controller: _otherIncome,
          label: l10n.otherIncome,
          icon: Icons.add_card,
          required: false,
          keyboardType: money,
          validator: validateMoney,
        ),
        AppTextField(
          controller: _pan,
          label: l10n.pan,
          icon: Icons.pin_outlined,
          required: _isSalaried,
          digitsOnly: true,
          maxLength: 9,
          validator: validatePan,
        ),
      ],
    );
  }
}
