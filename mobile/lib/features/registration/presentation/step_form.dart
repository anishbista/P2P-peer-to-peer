import 'package:flutter/material.dart';

import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/motion.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import 'error_text.dart';

/// Shared body of every step: heading, fields, one main button, and the
/// busy and error handling around it.
class StepForm extends StatefulWidget {
  const StepForm({
    super.key,
    this.icon,
    required this.title,
    this.help,
    required this.children,
    required this.submitLabel,
    required this.onSubmit,
    this.askFirst,
    this.secondaryLabel,
    this.onSecondary,
    this.isEntry = false,
    this.secondaryIcon,
    this.isSecondaryInside = false,
  });

  /// The calm light layout for an [EntryScaffold]: everything in the middle,
  /// the main button at the bottom.
  final bool isEntry;

  /// Only with [isEntry]. Null: the mark of the look.
  final IconData? icon;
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
  final IconData? secondaryIcon;

  /// Right below the fields instead of below the main button.
  final bool isSecondaryInside;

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
    if (widget.isEntry) return _entry(context);
    final l10n = AppLocalizations.of(context);
    return SheetPage(
      hero: PageHeading(
        icon: widget.icon!,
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
            _mainButton(),
            if (widget.secondaryLabel != null) _secondButton(),
          ],
        ),
      ),
    );
  }

  Widget _mainButton() => FilledButton(
    onPressed: _busy || widget.onSubmit == null ? null : _submit,
    child: _busy
        ? const SizedBox.square(
            dimension: AppSpacing.s5,
            child: CircularProgressIndicator(strokeWidth: 2),
          )
        : Text(widget.submitLabel, textAlign: TextAlign.center),
  );

  Widget _secondButton() => Padding(
    padding: const EdgeInsets.only(top: AppSpacing.s2),
    child: TextButton.icon(
      onPressed: _busy || widget.onSecondary == null
          ? null
          : () => _run(widget.onSecondary!),
      icon: widget.secondaryIcon == null
          ? null
          : Icon(widget.secondaryIcon, size: 20),
      label: Text(widget.secondaryLabel!, textAlign: TextAlign.center),
    ),
  );

  Widget _entry(BuildContext context) {
    // The top part and the buttons drift apart when there is room.
    return LayoutBuilder(
      builder: (context, limits) => SingleChildScrollView(
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: limits.maxHeight),
          child: Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.s5,
              vertical: AppSpacing.s4,
            ),
            child: Form(
              key: _formKey,
              child: Column(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  _entryTop(context),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const SizedBox(height: AppSpacing.s4),
                      _mainButton(),
                      if (widget.secondaryLabel != null &&
                          !widget.isSecondaryInside)
                        _secondButton(),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _entryTop(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        RiseIn(
          child: Center(
            child: switch (widget.icon) {
              final icon? => IconBadge(icon),
              null => BrandMark(
                height: 64,
                color: context.look.primary,
                first: context.look.copperDeep,
              ),
            },
          ),
        ),
        const SizedBox(height: AppSpacing.s4),
        Text(
          widget.title,
          textAlign: TextAlign.center,
          style: text.headlineMedium,
        ),
        if (widget.help case final help?) ...[
          const SizedBox(height: AppSpacing.s1),
          Text(
            help,
            textAlign: TextAlign.center,
            style: text.bodyLarge?.copyWith(color: context.look.muted),
          ),
        ],
        const SizedBox(height: AppSpacing.s5),
        ...widget.children,
        if (widget.secondaryLabel != null && widget.isSecondaryInside)
          _secondButton(),
        if (_error != null) Notice.error(errorText(l10n, _error!)),
      ],
    );
  }
}
