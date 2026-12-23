import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/presentation/request_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/messages_repository.dart';
import '../domain/messages.dart';

String messageText(AppLocalizations l10n, Message message) {
  final amount = 'NPR ${message.data['amount']}';
  final asked = 'NPR ${message.data['asked']}';
  return switch (message.code) {
    'borrow_approved' => l10n.messageBorrowApproved(amount),
    'borrow_approved_less' => l10n.messageBorrowApprovedLess(amount, asked),
    'borrow_question' => l10n.messageBorrowQuestion,
    'borrow_declined' => l10n.messageBorrowDeclined(amount),
    'lend_approved' => l10n.messageLendApproved(amount),
    'lend_approved_less' => l10n.messageLendApprovedLess(amount, asked),
    'lend_question' => l10n.messageLendQuestion,
    'lend_declined' => l10n.messageLendDeclined(amount),
    _ => message.text,
  };
}

/// What our team decided or asked. A tap opens the request.
class MessagesScreen extends ConsumerWidget {
  const MessagesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(messagesProvider),
        icon: Icons.notifications_outlined,
        title: l10n.messagesTitle,
        onRetry: () => ref.invalidate(messagesProvider),
        data: (messages) => SheetPage(
          hero: PageHeading(
            icon: Icons.notifications_outlined,
            title: l10n.messagesTitle,
            help: l10n.messagesHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (messages.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noMessages, textAlign: TextAlign.center),
                ),
              for (final message in messages) _MessageTile(message),
            ],
          ),
        ),
      ),
    );
  }
}

class _MessageTile extends StatelessWidget {
  const _MessageTile(this.message);
  final Message message;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final request = message.request;
    return Card(
      child: InkWell(
        onTap: request == null
            ? null
            : () => openPage(context, _RequestOf(request)),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              IconBadge(switch (message.about) {
                'borrow' => Icons.south_west,
                'lend' => Icons.north_east,
                _ => Icons.notifications_outlined,
              }),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(messageText(l10n, message), style: text.bodyLarge),
                    Text(
                      bothDates(context, message.sentOn),
                      style: text.bodySmall,
                    ),
                    if (!message.isRead) ...[
                      const SizedBox(height: AppSpacing.s2),
                      StatusBadge(AppStatus.pending, label: l10n.messageNew),
                    ],
                  ],
                ),
              ),
              if (request != null)
                const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }
}

/// Loads the request of a message, then shows its normal page.
class _RequestOf extends ConsumerWidget {
  const _RequestOf(this.about);
  final (String, String) about;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final value = ref.watch(requestProvider(about));
    if (value case AsyncData(value: final request)) {
      return RequestScreen(request: request);
    }
    return RequestsPage(
      body: Loaded(
        value: value,
        icon: Icons.list_alt,
        title: AppLocalizations.of(context).messagesTitle,
        onRetry: () => ref.invalidate(requestProvider(about)),
        data: (_) => const SizedBox(),
      ),
    );
  }
}
