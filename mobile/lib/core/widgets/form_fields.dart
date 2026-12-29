import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../l10n/app_localizations.dart';
import '../format/dates.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';

/// Validators return an error message, or null when the value is fine.
/// They are skipped for empty optional fields.
String? validateMoney(AppLocalizations l10n, String value) =>
    RegExp(r'^\d{1,12}(\.\d{1,2})?$').hasMatch(value)
    ? null
    : l10n.fieldInvalid;

String? validatePan(AppLocalizations l10n, String value) =>
    RegExp(r'^\d{9}$').hasMatch(value) ? null : l10n.errorPan;

/// Heading that splits a long page into parts.
class FormSection extends StatelessWidget {
  const FormSection(this.title, {super.key});
  final String title;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(
      AppSpacing.s1,
      AppSpacing.s2,
      0,
      AppSpacing.s3,
    ),
    child: Row(
      children: [
        if (context.look.isWoven) ...[
          Transform.rotate(
            angle: math.pi / 4,
            child: SizedBox.square(
              dimension: AppSpacing.s2,
              child: ColoredBox(color: context.look.copperDeep),
            ),
          ),
          const SizedBox(width: AppSpacing.s3),
        ],
        Flexible(
          child: Text(title, style: Theme.of(context).textTheme.titleLarge),
        ),
      ],
    ),
  );
}

class AppTextField extends StatelessWidget {
  const AppTextField({
    super.key,
    required this.controller,
    required this.label,
    this.icon,
    this.required = true,
    this.digitsOnly = false,
    this.maxLength,
    this.keyboardType,
    this.prefixText,
    this.validator,
    this.style,
    this.helper,
    this.lines = 1,
  });

  final TextEditingController controller;
  final String label;
  final String? helper;

  /// More than one: a taller box that grows with the text.
  final int lines;
  final IconData? icon;
  final bool required;
  final bool digitsOnly;
  final int? maxLength;
  final TextInputType? keyboardType;
  final String? prefixText;
  final String? Function(AppLocalizations l10n, String value)? validator;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: TextFormField(
        controller: controller,
        style: style,
        minLines: lines,
        maxLines: lines == 1 ? 1 : null,
        keyboardType: digitsOnly ? TextInputType.number : keyboardType,
        inputFormatters: [
          if (digitsOnly) FilteringTextInputFormatter.digitsOnly,
          if (maxLength != null) LengthLimitingTextInputFormatter(maxLength),
        ],
        decoration: InputDecoration(
          labelText: required ? label : '$label (${l10n.optional})',
          helperText: helper,
          helperMaxLines: 3,
          errorMaxLines: 3,
          prefixIcon: icon == null ? null : Icon(icon),
          prefixText: prefixText,
        ),
        validator: (raw) {
          final value = raw?.trim() ?? '';
          if (value.isEmpty) return required ? l10n.fieldRequired : null;
          return validator?.call(l10n, value);
        },
      ),
    );
  }
}

/// Password input with a button to show what was typed.
class PasswordField extends StatefulWidget {
  const PasswordField({
    super.key,
    required this.controller,
    required this.label,
    this.isNew = false,
    this.mustMatch,
  });

  final TextEditingController controller;
  final String label;

  /// Shows the rule for new passwords below the field.
  final bool isNew;

  /// For "type it again": the field this one must equal.
  final TextEditingController? mustMatch;

  @override
  State<PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<PasswordField> {
  bool _visible = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: TextFormField(
        controller: widget.controller,
        obscureText: !_visible,
        autocorrect: false,
        enableSuggestions: false,
        decoration: InputDecoration(
          labelText: widget.label,
          helperText: widget.isNew ? l10n.passwordRule : null,
          helperMaxLines: 3,
          errorMaxLines: 3,
          prefixIcon: const Icon(Icons.lock_outline),
          suffixIcon: IconButton(
            tooltip: _visible ? l10n.hidePassword : l10n.showPassword,
            icon: Icon(_visible ? Icons.visibility_off : Icons.visibility),
            onPressed: () => setState(() => _visible = !_visible),
          ),
        ),
        validator: (value) {
          if (value == null || value.isEmpty) return l10n.fieldRequired;
          if (widget.isNew && value.length < 8) return l10n.errorPasswordWeak;
          final other = widget.mustMatch;
          if (other != null && value != other.text) {
            return l10n.errorPasswordMatch;
          }
          return null;
        },
      ),
    );
  }
}

/// Nepali mobile number, typed without the country code.
class PhoneField extends StatelessWidget {
  const PhoneField({super.key, required this.controller});
  final TextEditingController controller;

  @override
  Widget build(BuildContext context) => AppTextField(
    controller: controller,
    label: AppLocalizations.of(context).phoneLabel,
    icon: Icons.phone_outlined,
    prefixText: '+977 ',
    digitsOnly: true,
    maxLength: 10,
    validator: (l10n, value) =>
        RegExp(r'^9[78]\d{8}$').hasMatch(value) ? null : l10n.errorPhone,
  );
}

/// The 6-digit SMS code.
class CodeField extends StatelessWidget {
  const CodeField({super.key, required this.controller});
  final TextEditingController controller;

  @override
  Widget build(BuildContext context) => AppTextField(
    controller: controller,
    label: AppLocalizations.of(context).otpLabel,
    icon: Icons.sms_outlined,
    digitsOnly: true,
    maxLength: 6,
    style: Theme.of(context).textTheme.titleMedium?.copyWith(
      fontSize: 22,
      letterSpacing: AppSpacing.s2,
    ),
    validator: (l10n, value) => value.length == 6 ? null : l10n.fieldInvalid,
  );
}

class AppDropdown extends StatelessWidget {
  const AppDropdown({
    super.key,
    required this.label,
    this.icon,
    required this.value,
    required this.options,
    required this.onChanged,
    this.helper,
  });

  final String label;
  final String? helper;
  final IconData? icon;
  final String? value;

  /// API value to translated label.
  final Map<String, String> options;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: DropdownButtonFormField<String>(
        value: options.containsKey(value) ? value : null,
        isExpanded: true,
        borderRadius: BorderRadius.circular(AppRadius.notice),
        dropdownColor: AppColors.surface,
        decoration: InputDecoration(
          labelText: label,
          helperText: helper,
          helperMaxLines: 3,
          prefixIcon: icon == null ? null : Icon(icon),
        ),
        items: [
          for (final MapEntry(:key, :value) in options.entries)
            DropdownMenuItem(value: key, child: Text(value)),
        ],
        onChanged: onChanged,
        validator: (value) => value == null ? l10n.fieldRequired : null,
      ),
    );
  }
}

/// Date of birth picker that only offers dates for people aged 18 or over.
class BirthDateField extends StatelessWidget {
  const BirthDateField({
    super.key,
    required this.value,
    required this.onChanged,
  });

  final DateTime? value;
  final ValueChanged<DateTime> onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: FormField<DateTime>(
        initialValue: value,
        validator: (value) => value == null ? l10n.fieldRequired : null,
        builder: (field) => InkWell(
          onTap: () async {
            final now = DateTime.now();
            final latest = DateTime(now.year - 18, now.month, now.day);
            final current = field.value;
            final picked = await showDatePicker(
              context: context,
              firstDate: DateTime(1920),
              lastDate: latest,
              initialDate: current == null || current.isAfter(latest)
                  ? latest
                  : current,
              initialDatePickerMode: DatePickerMode.year,
            );
            if (picked == null) return;
            field.didChange(picked);
            onChanged(picked);
          },
          child: InputDecorator(
            isEmpty: field.value == null,
            decoration: InputDecoration(
              labelText: l10n.dateOfBirth,
              errorText: field.errorText,
              prefixIcon: const Icon(Icons.cake_outlined),
              suffixIcon: const Icon(Icons.calendar_today),
            ),
            child: field.value == null
                ? const SizedBox(height: 24) // As tall as the other fields.
                : Text(
                    bothDates(context, field.value!),
                    style: Theme.of(context).textTheme.bodyLarge,
                  ),
          ),
        ),
      ),
    );
  }
}
