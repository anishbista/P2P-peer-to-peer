import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/widgets/form_fields.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/registration_controller.dart';
import '../../domain/registration.dart';
import '../labels.dart';
import '../step_form.dart';

class PersonalStep extends ConsumerStatefulWidget {
  const PersonalStep({super.key, required this.initial});
  final PersonalDetails? initial;

  @override
  ConsumerState<PersonalStep> createState() => _PersonalStepState();
}

class _PersonalStepState extends ConsumerState<PersonalStep> {
  late final _firstName = TextEditingController(
    text: widget.initial?.firstName,
  );
  late final _middleName = TextEditingController(
    text: widget.initial?.middleName,
  );
  late final _lastName = TextEditingController(text: widget.initial?.lastName);
  late final _email = TextEditingController(text: widget.initial?.email);
  late final _district = TextEditingController(text: widget.initial?.district);
  late final _municipality = TextEditingController(
    text: widget.initial?.municipality,
  );
  late final _ward = TextEditingController(
    text: widget.initial?.ward.toString(),
  );
  late DateTime? _dateOfBirth = widget.initial?.dateOfBirth;
  late String? _gender = widget.initial?.gender;
  late String? _province = widget.initial?.province;

  @override
  void dispose() {
    for (final controller in [
      _firstName,
      _middleName,
      _lastName,
      _email,
      _district,
      _municipality,
      _ward,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _save() {
    final details = PersonalDetails(
      firstName: _firstName.text.trim(),
      middleName: _middleName.text.trim(),
      lastName: _lastName.text.trim(),
      dateOfBirth: _dateOfBirth!,
      gender: _gender!,
      email: _email.text.trim(),
      province: _province!,
      district: _district.text.trim(),
      municipality: _municipality.text.trim(),
      ward: int.parse(_ward.text),
    );
    return ref
        .read(registrationProvider.notifier)
        .save((repository) => repository.savePersonal(details));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return StepForm(
      icon: stepIcon(RegistrationStep.personal),
      title: l10n.stepPersonal,
      submitLabel: l10n.continueButton,
      onSubmit: _save,
      children: [
        FormSection(l10n.sectionName),
        AppTextField(
          controller: _firstName,
          label: l10n.firstName,
          icon: Icons.person_outline,
          maxLength: 60,
        ),
        AppTextField(
          controller: _middleName,
          label: l10n.middleName,
          icon: Icons.person_outline,
          required: false,
          maxLength: 60,
        ),
        AppTextField(
          controller: _lastName,
          label: l10n.lastName,
          icon: Icons.person_outline,
          maxLength: 60,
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
        FormSection(l10n.sectionAddress),
        AppTextField(
          controller: _email,
          label: l10n.email,
          icon: Icons.mail_outline,
          required: false,
          keyboardType: TextInputType.emailAddress,
          validator: (l10n, value) =>
              RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(value)
              ? null
              : l10n.fieldInvalid,
        ),
        AppDropdown(
          label: l10n.province,
          icon: Icons.map_outlined,
          value: _province,
          options: provinceOptions(l10n),
          onChanged: (value) => _province = value,
        ),
        AppTextField(
          controller: _district,
          label: l10n.district,
          icon: Icons.location_city,
          maxLength: 60,
        ),
        AppTextField(
          controller: _municipality,
          label: l10n.municipality,
          icon: Icons.apartment,
          maxLength: 100,
        ),
        AppTextField(
          controller: _ward,
          label: l10n.ward,
          icon: Icons.tag,
          digitsOnly: true,
          maxLength: 2,
          validator: (l10n, value) {
            final ward = int.parse(value);
            return ward >= 1 && ward <= 33 ? null : l10n.fieldInvalid;
          },
        ),
      ],
    );
  }
}
