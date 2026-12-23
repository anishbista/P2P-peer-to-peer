import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/widgets/form_fields.dart';
import '../../../../core/widgets/notice.dart';
import '../../../../core/widgets/photo_field.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

/// Optional step: upload the certificate, then confirm what was read from it.
class TdsStep extends ConsumerStatefulWidget {
  const TdsStep({super.key, required this.initial});
  final TdsDetails? initial;

  @override
  ConsumerState<TdsStep> createState() => _TdsStepState();
}

class _TdsStepState extends ConsumerState<TdsStep> {
  late bool _uploading = widget.initial == null;
  String? _photo;

  Future<void> _upload() async {
    await ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.uploadTds(_photo!));
    if (mounted) setState(() => _uploading = false);
  }

  Future<void> _skip() => ref
      .read(registrationProvider.notifier)
      .save((repository) => repository.skipTds());

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final details = widget.initial;
    if (!_uploading && details != null) {
      return _TdsConfirmForm(
        initial: details,
        onUploadAgain: () async => setState(() {
          _photo = null;
          _uploading = true;
        }),
      );
    }
    return StepForm(
      key: const ValueKey('tds-upload'),
      icon: stepIcon(RegistrationStep.tds),
      title: l10n.stepTds,
      help: l10n.tdsHelp,
      submitLabel: l10n.continueButton,
      onSubmit: _photo == null ? null : _upload,
      secondaryLabel: l10n.skipButton,
      onSecondary: _skip,
      children: [
        PhotoField(
          label: l10n.tdsCertificate,
          path: _photo,
          onPicked: (path) => setState(() => _photo = path),
        ),
        Notice(l10n.photoPrivacy),
      ],
    );
  }
}

class _TdsConfirmForm extends ConsumerStatefulWidget {
  const _TdsConfirmForm({required this.initial, required this.onUploadAgain});
  final TdsDetails initial;
  final Future<void> Function() onUploadAgain;

  @override
  ConsumerState<_TdsConfirmForm> createState() => _TdsConfirmFormState();
}

class _TdsConfirmFormState extends ConsumerState<_TdsConfirmForm> {
  late final _fiscalYear = TextEditingController(
    text: widget.initial.fiscalYear,
  );
  late final _employer = TextEditingController(text: widget.initial.employer);
  late final _pan = TextEditingController(text: widget.initial.pan);
  late final _gross = TextEditingController(text: widget.initial.grossIncome);
  late final _tax = TextEditingController(text: widget.initial.taxDeducted);

  @override
  void dispose() {
    for (final controller in [_fiscalYear, _employer, _pan, _gross, _tax]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _save() {
    final details = TdsDetails(
      fiscalYear: _fiscalYear.text.trim(),
      employer: _employer.text.trim(),
      pan: _pan.text,
      grossIncome: _gross.text.trim(),
      taxDeducted: _tax.text.trim(),
    );
    return ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.confirmTds(details));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    const money = TextInputType.numberWithOptions(decimal: true);
    return StepForm(
      icon: stepIcon(RegistrationStep.tds),
      title: l10n.stepTds,
      help: l10n.checkExtracted,
      submitLabel: l10n.saveButton,
      onSubmit: _save,
      secondaryLabel: l10n.uploadAgain,
      onSecondary: widget.onUploadAgain,
      children: [
        AppTextField(
          controller: _fiscalYear,
          label: l10n.fiscalYear,
          icon: Icons.date_range,
          maxLength: 7,
          validator: (l10n, value) => RegExp(r'^\d{4}/\d{2}$').hasMatch(value)
              ? null
              : l10n.fieldInvalid,
        ),
        AppTextField(
          controller: _employer,
          label: l10n.employer,
          icon: Icons.business,
          maxLength: 150,
        ),
        AppTextField(
          controller: _pan,
          label: l10n.pan,
          icon: Icons.pin_outlined,
          digitsOnly: true,
          maxLength: 9,
          validator: validatePan,
        ),
        AppTextField(
          controller: _gross,
          label: l10n.grossIncome,
          icon: Icons.account_balance_wallet_outlined,
          keyboardType: money,
          validator: validateMoney,
        ),
        AppTextField(
          controller: _tax,
          label: l10n.taxDeducted,
          icon: Icons.receipt_long_outlined,
          keyboardType: money,
          validator: validateMoney,
        ),
      ],
    );
  }
}
