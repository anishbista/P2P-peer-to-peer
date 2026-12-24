import 'package:flutter/material.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import 'error_text.dart';

/// Shared body of every step: heading, fields, one main button, and the
/// busy and error handling around it.
class StepForm extends StatefulWidget {
  const StepForm({
    super.key,
    required this.icon,
    required this.title,
    this.help,
    required this.children,
    required this.submitLabel,
    required this.onSubmit,
    this.askFirst,
    this.secondaryLabel,
    this.onSecondary,
  });

  final IconData icon;
  final String title;
  final String? help;
  final List<Widget> children;
  final String submitLabel;

  /// Runs after validation. Null disables the button.
  final Future<void> Function()? onSubmit;

  /// Asks the user once more after validation. No means: nothing happens.
  final Future<bool> Function()? askFirst;
  final String? secondaryLabel;
  final Future<void> Function()? onSecondary;

  @override
  State<StepForm> createState() => _StepFormState();
}

class _StepFormState extends State<StepForm> {
  final _formKey = GlobalKey<FormState>();
  bool _busy = false;
  Object? _error;

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    if (!_formKey.currentState!.validate()) return;
    final sure = await widget.askFirst?.call() ?? true;
    if (sure && mounted) await _run(widget.onSubmit!);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return SheetPage(
      hero: PageHeading(
        icon: widget.icon,
        title: widget.title,
        help: widget.help,
      ),
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            ...widget.children,
            if (_error != null) Notice.error(errorText(l10n, _error!)),
            const SizedBox(height: AppSpacing.s2),
            FilledButton(
              onPressed: _busy || widget.onSubmit == null ? null : _submit,
              child: _busy
                  ? const SizedBox.square(
                      dimension: AppSpacing.s5,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(widget.submitLabel),
            ),
            if (widget.secondaryLabel != null)
              Padding(
                padding: const EdgeInsets.only(top: AppSpacing.s2),
                child: TextButton(
                  onPressed: _busy || widget.onSecondary == null
                      ? null
                      : () => _run(widget.onSecondary!),
                  child: Text(
                    widget.secondaryLabel!,
                    textAlign: TextAlign.center,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
