import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../l10n/app_localizations.dart';
import '../theme/look.dart';
import '../theme/tokens.dart';

/// The 6-digit SMS code: one round box for each digit. Below the boxes it is
/// one ordinary text field, so pasting, SMS autofill and screen readers work.
class CodeField extends StatefulWidget {
  const CodeField({
    super.key,
    required this.controller,
    this.autofocus = false,
  });
  final TextEditingController controller;
  final bool autofocus;

  static const length = 6;

  @override
  State<CodeField> createState() => _CodeFieldState();
}

class _CodeFieldState extends State<CodeField> {
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    _focus.addListener(_redraw);
    widget.controller.addListener(_redraw);
  }

  @override
  void dispose() {
    widget.controller.removeListener(_redraw);
    _focus.dispose();
    super.dispose();
  }

  void _redraw() => setState(() {});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    const gap = AppSpacing.s2;
    const count = CodeField.length;
    // As large as fits beside the widest margins of a page.
    final room = MediaQuery.sizeOf(context).width - 2 * AppSpacing.s5;
    final size = math.min(52.0, (room - gap * (count - 1)) / count);
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: Column(
        children: [
          ExcludeSemantics(
            child: Text(
              l10n.otpLabel,
              textAlign: TextAlign.center,
              style: text.titleMedium,
            ),
          ),
          const SizedBox(height: AppSpacing.s3),
          Stack(
            alignment: Alignment.topCenter,
            children: [
              ExcludeSemantics(
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    for (var i = 0; i < count; i++) ...[
                      if (i > 0) const SizedBox(width: gap),
                      _box(context, i, size),
                    ],
                  ],
                ),
              ),
              _field(l10n, size),
            ],
          ),
        ],
      ),
    );
  }

  Widget _box(BuildContext context, int index, double size) {
    final look = context.look;
    final code = widget.controller.text;
    final isNext =
        _focus.hasFocus && index == math.min(code.length, CodeField.length - 1);
    final isFilled = index < code.length;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 150),
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: isFilled ? look.primarySoft : AppColors.surface,
        border: Border.all(
          color: isNext || isFilled ? look.link : look.borderStrong,
          width: isNext ? 2 : 1,
        ),
        boxShadow: [
          if (isNext)
            BoxShadow(
              color: look.link.withValues(alpha: 0.18),
              spreadRadius: AppSpacing.s1,
            ),
        ],
      ),
      child: Text(
        isFilled ? code[index] : '',
        textScaler: TextScaler.noScaling,
        style: Theme.of(
          context,
        ).textTheme.titleMedium?.copyWith(fontSize: 22, height: 1),
      ),
    );
  }

  /// The real field. Its text cannot be seen: the boxes show it.
  Widget _field(AppLocalizations l10n, double size) {
    const nothing = TextStyle(color: Colors.transparent, fontSize: 1);
    return TextFormField(
      controller: widget.controller,
      focusNode: _focus,
      autofocus: widget.autofocus,
      showCursor: false,
      enableInteractiveSelection: false,
      style: nothing,
      keyboardType: TextInputType.number,
      autofillHints: const [AutofillHints.oneTimeCode],
      inputFormatters: [
        FilteringTextInputFormatter.digitsOnly,
        LengthLimitingTextInputFormatter(CodeField.length),
      ],
      decoration: InputDecoration(
        labelText: l10n.otpLabel,
        labelStyle: nothing,
        floatingLabelBehavior: FloatingLabelBehavior.never,
        filled: false,
        border: InputBorder.none,
        enabledBorder: InputBorder.none,
        focusedBorder: InputBorder.none,
        errorBorder: InputBorder.none,
        focusedErrorBorder: InputBorder.none,
        errorMaxLines: 3,
        constraints: BoxConstraints(minHeight: size),
        contentPadding: EdgeInsets.symmetric(vertical: size / 2 - 1),
        isDense: true,
      ),
      validator: (raw) => switch (raw?.length ?? 0) {
        0 => l10n.fieldRequired,
        CodeField.length => null,
        _ => l10n.fieldInvalid,
      },
    );
  }
}
