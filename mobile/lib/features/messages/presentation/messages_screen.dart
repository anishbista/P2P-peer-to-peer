import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/theme/look.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/icon_badge.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../core/widgets/status_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../../complaints/presentation/complaints_screen.dart';
import '../../loans/presentation/loans_screen.dart';
import '../../loans/presentation/portfolio_screen.dart';
import '../../market/data/market_repository.dart';
import '../../market/presentation/pledges_screen.dart';
import '../../requests/data/requests_repository.dart';
import '../../requests/presentation/request_screen.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/messages_repository.dart';
import '../domain/messages.dart';

/// [until] is the date in the message, as the user reads it.
String messageText(
  AppLocalizations l10n,
  Message message, [
  String until = '',
]) {
  final amount = 'NPR ${message.data['amount']}';
  final asked = 'NPR ${message.data['asked']}';
  final days = '${message.data['days']}';
  final principal = 'NPR ${message.data['principal']}';
  final interest = 'NPR ${message.data['interest']}';
  return switch (message.code) {
    'borrow_approved' => l10n.messageBorrowApproved(amount),
    'borrow_approved_less' => l10n.messageBorrowApprovedLess(amount, asked),
    'borrow_question' => l10n.messageBorrowQuestion,
    'borrow_declined' => l10n.messageBorrowDeclined(amount),
    'lend_approved' => l10n.messageLendApproved(amount),
    'lend_approved_less' => l10n.messageLendApprovedLess(amount, asked),
    'lend_question' => l10n.messageLendQuestion,
    'lend_declined' => l10n.messageLendDeclined(amount),
    'borrow_filled' => l10n.messageBorrowFilled(amount),
    'borrow_expired' => l10n.messageBorrowExpired(amount),
    'pledge_filled' => l10n.messagePledgeFilled(amount),
    'borrow_unsigned' => l10n.messageBorrowUnsigned(amount),
    'borrow_sign' => l10n.messageBorrowSign(amount, until),
    'pledge_sign' => l10n.messagePledgeSign(amount, until),
    'borrow_signed' => l10n.messageBorrowSigned(amount),
    'pledge_signed' => l10n.messagePledgeSigned(amount),
    'borrow_fee' => l10n.messageBorrowFee(amount, until),
    'borrow_paid' => l10n.messageBorrowPaid(amount),
    'borrow_refunded' => l10n.messageBorrowRefunded(amount),
    'pledge_send' => l10n.messagePledgeSend(amount, until),
    'pledge_lent' => l10n.messagePledgeLent(amount),
    'pledge_failed' => l10n.messagePledgeFailed(amount),
    'pledge_refund' => l10n.messagePledgeRefund(amount),
    'pledge_refunded' => l10n.messagePledgeRefunded(amount),
    'pledge_returned' => l10n.messagePledgeReturned(amount),
    'loan_due_soon' => l10n.messageLoanDueSoon(amount, until),
    'loan_due_today' => l10n.messageLoanDueToday(amount, until),
    'loan_payment_arrived' => l10n.messageLoanPaymentArrived(amount),
    'loan_payment_failed' => l10n.messageLoanPaymentFailed(amount),
    'loan_late' => l10n.messageLoanLate(amount, until),
    'loan_caught_up' => l10n.messageLoanCaughtUp,
    'loan_defaulted' => l10n.messageLoanDefaulted(days),
    'loan_written_off' => l10n.messageLoanWrittenOff(amount),
    'loan_closed' => l10n.messageLoanClosed(amount),
    'lent_paid' => l10n.messageLentPaid(amount, principal, interest),
    'lent_late' => l10n.messageLentLate(amount, until),
    'lent_caught_up' => l10n.messageLentCaughtUp(amount),
    'lent_defaulted' => l10n.messageLentDefaulted(
      amount,
      days,
      'NPR ${message.data['left']}',
    ),
    'lent_written_off' => l10n.messageLentWrittenOff(
      amount,
      'NPR ${message.data['lost']}',
    ),
    'lent_recovered' => l10n.messageLentRecovered(amount, principal, interest),
    'lent_closed' => l10n.messageLentClosed(amount),
    'complaint_answered' => l10n.messageComplaintAnswered(until),
    _ => message.text,
  };
}

/// News about requests, pledges and loans. A tap opens what it is about.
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
    final target = message.target;
    final until = DateTime.tryParse(message.data['until'] ?? '');
    return Card(
      child: InkWell(
        onTap: target == null
            ? null
            : () => openPage(context, switch (target) {
                ('pledge', final id) => _PledgeOf(id),
                ('loan', final id) => LoanScreen(id: id),
                ('lent', final id) => LentLoanScreen(pledgeId: id),
                ('complaint', final id) => ComplaintScreen(id: id),
                _ => _RequestOf(target),
              }),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.s4),
          child: Row(
            children: [
              IconBadge(switch (message.about) {
                'borrow' => Icons.south_west,
                'lend' => Icons.north_east,
                'pledge' => Icons.handshake_outlined,
                'loan' => Icons.payments_outlined,
                'lent' => Icons.savings_outlined,
                'complaint' => Icons.feedback_outlined,
                _ => Icons.notifications_outlined,
              }),
              const SizedBox(width: AppSpacing.s4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      messageText(
                        l10n,
                        message,
                        until == null ? '' : bothDates(context, until),
                      ),
                      style: text.bodyLarge,
                    ),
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
              if (target != null)
                Icon(Icons.chevron_right, color: context.look.muted),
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

/// The same for a pledge.
class _PledgeOf extends ConsumerWidget {
  const _PledgeOf(this.id);
  final String id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final value = ref.watch(pledgeProvider(id));
    if (value case AsyncData(value: final pledge)) {
      return PledgeScreen(pledge: pledge);
    }
    return RequestsPage(
      body: Loaded(
        value: value,
        icon: Icons.handshake_outlined,
        title: AppLocalizations.of(context).messagesTitle,
        onRetry: () => ref.invalidate(pledgeProvider(id)),
        data: (_) => const SizedBox(),
      ),
    );
  }
}
