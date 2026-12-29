import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../registration/presentation/step_form.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/complaints_repository.dart';
import '../domain/complaints.dart';

const _icon = Icons.feedback_outlined;

String topicText(AppLocalizations l10n, ComplaintTopic topic) =>
    switch (topic) {
      ComplaintTopic.payment => l10n.topicPayment,
      ComplaintTopic.loan => l10n.topicLoan,
      ComplaintTopic.account => l10n.topicAccount,
      ComplaintTopic.staff => l10n.topicStaff,
      ComplaintTopic.other => l10n.topicOther,
    };

({AppStatus colour, String label}) _status(
  AppLocalizations l10n,
  Complaint complaint,
) => complaint.answeredOn == null
    ? (colour: AppStatus.pending, label: l10n.complaintOpen)
    : (colour: AppStatus.completed, label: l10n.complaintAnswered);

/// All complaints of this person, and a button to send one.
class ComplaintsScreen extends ConsumerWidget {
  const ComplaintsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(complaintsProvider),
        icon: _icon,
        title: l10n.complaintsTitle,
        onRetry: () => ref.invalidate(complaintsProvider),
        data: (complaints) => SheetPage(
          hero: PageHeading(
            icon: _icon,
            title: l10n.complaintsTitle,
            help: l10n.complaintsHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              FilledButton(
                onPressed: () => openPage(context, const NewComplaintScreen()),
                child: Text(l10n.complaintNew),
              ),
              const SizedBox(height: AppSpacing.s4),
              if (complaints.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noComplaints, textAlign: TextAlign.center),
                ),
              for (final complaint in complaints) _Tile(complaint),
            ],
          ),
        ),
      ),
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile(this.complaint);
  final Complaint complaint;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final status = _status(l10n, complaint);
    return Card(
      child: InkWell(
        onTap: () => openPage(context, ComplaintScreen(id: complaint.id)),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              const IconBadge(_icon),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      topicText(l10n, complaint.topic),
                      style: text.titleMedium,
                    ),
                    Text(
                      complaint.text,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: text.bodyMedium,
                    ),
                    Text(
                      bothDates(context, complaint.sentOn),
                      style: text.bodySmall,
                    ),
                    const SizedBox(height: AppSpacing.s2),
                    StatusBadge(status.colour, label: status.label),
                  ],
                ),
              ),
              Icon(Icons.chevron_right, color: context.look.muted),
            ],
          ),
        ),
      ),
    );
  }
}

/// One complaint: when an answer comes, or the answer.
class ComplaintScreen extends ConsumerWidget {
  const ComplaintScreen({super.key, required this.id});
  final String id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(complaintProvider(id)),
        icon: _icon,
        title: l10n.complaintsTitle,
        onRetry: () => ref.invalidate(complaintProvider(id)),
        data: (complaint) => SheetPage(
          hero: PageHeading(
            icon: _icon,
            title: topicText(l10n, complaint.topic),
            help: l10n.complaintSentOn(bothDates(context, complaint.sentOn)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (complaint.answeredOn case final date?) ...[
                FormSection(l10n.complaintAnswer),
                _Words(complaint.answer, bothDates(context, date)),
              ] else
                Notice(
                  l10n.complaintDue(bothDates(context, complaint.dueOn)),
                  icon: Icons.schedule,
                  color: AppColors.warning,
                  soft: AppColors.warningSoft,
                ),
              FormSection(l10n.complaintYours),
              _Words(complaint.text),
            ],
          ),
        ),
      ),
    );
  }
}

class _Words extends StatelessWidget {
  const _Words(this.words, [this.date]);
  final String words;
  final String? date;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.s4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(words, style: text.bodyLarge),
            if (date case final date?) Text(date, style: text.bodySmall),
          ],
        ),
      ),
    );
  }
}

class NewComplaintScreen extends ConsumerStatefulWidget {
  const NewComplaintScreen({super.key});

  @override
  ConsumerState<NewComplaintScreen> createState() => _NewComplaintScreenState();
}

class _NewComplaintScreenState extends ConsumerState<NewComplaintScreen> {
  // The server checks the same limit.
  static const _longest = 1000;

  final _text = TextEditingController();
  String? _topic;

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final send = ref.read(sendComplaintProvider);
    final sent = await send(ComplaintTopic.fromKey(_topic!), _text.text.trim());
    if (mounted) await replacePage(context, ComplaintScreen(id: sent.id));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: StepForm(
        icon: _icon,
        title: l10n.complaintNew,
        help: l10n.complaintNewHelp,
        submitLabel: l10n.complaintSend,
        onSubmit: _send,
        children: [
          AppDropdown(
            label: l10n.complaintTopic,
            icon: Icons.label_outline,
            value: _topic,
            options: {
              for (final topic in ComplaintTopic.values)
                topic.key: topicText(l10n, topic),
            },
            onChanged: (value) => _topic = value,
          ),
          AppTextField(
            controller: _text,
            label: l10n.complaintText,
            helper: l10n.complaintTextHelp,
            lines: 5,
            maxLength: _longest,
          ),
        ],
      ),
    );
  }
}
