import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/device/pdf_picker.dart';
import '../../../core/device/photo_picker.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/error_text.dart';
import '../domain/requests.dart';

/// The question of our team, a box for the answer, and files to add.
class AnswerForm extends ConsumerStatefulWidget {
  const AnswerForm({
    super.key,
    required this.question,
    required this.busy,
    required this.error,
    required this.onSend,
  });

  final StaffQuestion question;
  final bool busy;
  final Object? error;
  final void Function(String text, List<String> filePaths) onSend;

  @override
  ConsumerState<AnswerForm> createState() => _AnswerFormState();
}

class _AnswerFormState extends ConsumerState<AnswerForm> {
  // The server checks the same limits.
  static const _mostFiles = 3;
  static const _mostBytes = 5 * 1024 * 1024;

  final _form = GlobalKey<FormState>();
  final _text = TextEditingController();
  final _files = <String>[];

  /// What went wrong while adding a file.
  String? _fileProblem;

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  Future<void> _add(Future<String?> Function() pick) async {
    final l10n = AppLocalizations.of(context);
    String? problem;
    try {
      final path = await pick();
      if (path == null) return;
      if (await File(path).length() > _mostBytes) {
        problem = l10n.errorFileSize;
      } else if (mounted) {
        setState(() => _files.add(path));
      }
    } on PlatformException {
      problem = l10n.errorFileAccess;
    } on FileSystemException {
      problem = l10n.errorFileAccess;
    }
    if (mounted) setState(() => _fileProblem = problem);
  }

  void _send() {
    if (_form.currentState!.validate()) {
      widget.onSend(_text.text.trim(), List.of(_files));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final canAdd = !widget.busy && _files.length < _mostFiles;
    final photos = ref.read(photoPickerProvider);
    return Form(
      key: _form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          FormSection(l10n.questionTitle),
          Notice(
            widget.question.text,
            icon: Icons.help_outline,
            color: AppColors.warning,
            soft: AppColors.warningSoft,
          ),
          AppTextField(
            controller: _text,
            label: l10n.answerLabel,
            helper: l10n.answerHelp,
            maxLength: 1000,
            lines: 3,
          ),
          for (final (index, path) in _files.indexed)
            Card(
              child: ListTile(
                leading: Icon(
                  path.toLowerCase().endsWith('.pdf')
                      ? Icons.picture_as_pdf_outlined
                      : Icons.image_outlined,
                ),
                title: Text(l10n.fileNumber(index + 1)),
                trailing: IconButton(
                  tooltip: l10n.removeFile,
                  icon: const Icon(Icons.close),
                  onPressed: widget.busy
                      ? null
                      : () => setState(() => _files.removeAt(index)),
                ),
              ),
            ),
          if (_fileProblem case final problem?) Notice.error(problem),
          Wrap(
            spacing: AppSpacing.s3,
            runSpacing: AppSpacing.s3,
            children: [
              for (final (icon, label, pick) in [
                (
                  Icons.photo_camera_outlined,
                  l10n.takePhoto,
                  () => photos.pick(fromCamera: true),
                ),
                (
                  Icons.photo_library_outlined,
                  l10n.chooseFromGallery,
                  () => photos.pick(fromCamera: false),
                ),
                (
                  Icons.picture_as_pdf_outlined,
                  'PDF',
                  () => ref.read(pdfPickerProvider).pick(),
                ),
              ])
                OutlinedButton.icon(
                  onPressed: canAdd ? () => _add(pick) : null,
                  icon: Icon(icon),
                  label: Text(label),
                ),
            ],
          ),
          const SizedBox(height: AppSpacing.s4),
          if (widget.error case final error?)
            Notice.error(errorText(l10n, error)),
          FilledButton(
            onPressed: widget.busy ? null : _send,
            child: Text(l10n.sendAnswer),
          ),
          const SizedBox(height: AppSpacing.s4),
        ],
      ),
    );
  }
}

/// A question that was answered.
class AnsweredCard extends StatelessWidget {
  const AnsweredCard(this.question, {super.key});
  final StaffQuestion question;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(question.text, style: text.titleMedium),
            const SizedBox(height: AppSpacing.s3),
            Text(l10n.yourAnswer, style: text.bodySmall),
            Text(question.answer, style: text.bodyLarge),
            if (question.files > 0)
              Text(l10n.filesAdded(question.files), style: text.bodySmall),
          ],
        ),
      ),
    );
  }
}
