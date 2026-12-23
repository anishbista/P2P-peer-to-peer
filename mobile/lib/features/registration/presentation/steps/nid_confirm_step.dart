import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/widgets/form_fields.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class NidConfirmStep extends ConsumerStatefulWidget {
  const NidConfirmStep({super.key, required this.initial});
  final NidDetails initial;

  @override
  ConsumerState<NidConfirmStep> createState() => _NidConfirmStepState();
}

class _NidConfirmStepState extends ConsumerState<NidConfirmStep> {
  late final _nidNumber = TextEditingController(text: widget.initial.nidNumber);
  late final _fullName = TextEditingController(text: widget.initial.fullName);
  late final _fullNameNe = TextEditingController(
    text: widget.initial.fullNameNe,
  );
  late final _citizenship = TextEditingController(
    text: widget.initial.citizenshipNumber,
  );
  late final _address = TextEditingController(
    text: widget.initial.permanentAddress,
  );
  late final _father = TextEditingController(text: widget.initial.fatherName);
  late final _mother = TextEditingController(text: widget.initial.motherName);
  late DateTime? _dateOfBirth = widget.initial.dateOfBirth;
  late String? _gender = widget.initial.gender;
  bool _agreed = false;

  @override
  void dispose() {
    for (final controller in [
      _nidNumber,
      _fullName,
      _fullNameNe,
      _citizenship,
      _address,
      _father,
      _mother,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _save() {
    final details = NidDetails(
      nidNumber: _nidNumber.text.trim(),
      fullName: _fullName.text.trim(),
      fullNameNe: _fullNameNe.text.trim(),
      dateOfBirth: _dateOfBirth,
      gender: _gender!,
      citizenshipNumber: _citizenship.text.trim(),
      permanentAddress: _address.text.trim(),
      fatherName: _father.text.trim(),
      motherName: _mother.text.trim(),
    );
    return ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.confirmNid(details, consent: _agreed));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return StepForm(
      icon: stepIcon(RegistrationStep.nidConfirm),
      title: l10n.stepNidConfirm,
      help: l10n.checkExtracted,
      submitLabel: l10n.saveButton,
      onSubmit: _agreed ? _save : null,
      children: [
        FormSection(l10n.sectionCard),
        AppTextField(
          controller: _nidNumber,
          label: l10n.nidNumber,
          icon: Icons.badge_outlined,
          maxLength: 20,
        ),
        AppTextField(
          controller: _fullName,
          label: l10n.fullName,
          icon: Icons.person_outline,
          maxLength: 180,
        ),
        AppTextField(
          controller: _fullNameNe,
          label: l10n.fullNameNe,
          icon: Icons.translate,
          required: false,
          maxLength: 180,
        ),
        BirthDateField(
          value: _dateOfBirth,
          onChanged: (value) => _dateOfBirth = value,
        ),
        AppDropdown(
          label: l10n.gender,
          icon: Icons.wc,
          value: _gender,
          options: genderOptions(l10n),
          onChanged: (value) => _gender = value,
        ),
        AppTextField(
          controller: _citizenship,
          label: l10n.citizenshipNumber,
          icon: Icons.numbers,
          maxLength: 30,
        ),
        FormSection(l10n.sectionFamily),
        AppTextField(
          controller: _address,
          label: l10n.permanentAddress,
          icon: Icons.home_outlined,
          maxLength: 250,
        ),
        AppTextField(
          controller: _father,
          label: l10n.fatherName,
          icon: Icons.family_restroom,
          maxLength: 180,
        ),
        AppTextField(
          controller: _mother,
          label: l10n.motherName,
          icon: Icons.family_restroom,
          maxLength: 180,
        ),
        CheckboxListTile(
          value: _agreed,
          onChanged: (value) => setState(() => _agreed = value!),
          title: Text(l10n.nidConsent),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
      ],
    );
  }
}
