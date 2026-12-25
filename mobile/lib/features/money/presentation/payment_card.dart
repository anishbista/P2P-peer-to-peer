import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../l10n/app_localizations.dart';
import '../../payment_account/presentation/before_payment.dart';
import '../../registration/presentation/error_text.dart';
import '../domain/payment.dart';

/// The fee of a borrower or the share of a lender: the button to send it, and
/// where it is afterwards.
class PaymentCard extends ConsumerStatefulWidget {
  const PaymentCard({
    super.key,
    required this.payment,
    required this.isFee,
    required this.busy,
    required this.onPay,
    required this.onLookAgain,
  });

  final Payment payment;
  final bool isFee;
  final bool busy;

  /// After the person said yes.
  final VoidCallback onPay;
  final VoidCallback onLookAgain;

  @override
  ConsumerState<PaymentCard> createState() => _PaymentCardState();
}

class _PaymentCardState extends ConsumerState<PaymentCard> {
  /// While the account is looked up and the person decides.
  bool _asking = false;
  Object? _error;

  Payment get payment => widget.payment;
  bool get isFee => widget.isFee;
  bool get busy => widget.busy || _asking;

  Future<void> _ask(String title) async {
    final l10n = AppLocalizations.of(context);
    setState(() {
      _asking = true;
      _error = null;
    });
    var sure = false;
    try {
      sure = await confirmPayment(
        context,
        ref,
        title: '$title?',
        body: isFee ? l10n.payFeeBody : l10n.sendShareBody,
        yes: isFee ? l10n.payYes : l10n.sendYes,
      );
    } catch (error) {
      _error = error;
    }
    if (!mounted) return;
    setState(() => _asking = false);
    if (sure) widget.onPay();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final amount = formatRoundMoney(payment.amount);
    final parts = switch (payment.status) {
      PaymentStatus.due => _due(context, l10n, amount),
      PaymentStatus.asked => [
        _notice(l10n.payAsked(amount), Icons.schedule, AppStatus.pending),
        OutlinedButton(
          onPressed: busy ? null : widget.onLookAgain,
          child: Text(l10n.lookAgain),
        ),
      ],
      PaymentStatus.done => [
        _notice(
          isFee ? l10n.feePaid(amount) : l10n.shareArrived(amount),
          Icons.check_circle_outline,
          AppStatus.completed,
        ),
      ],
      PaymentStatus.failed => [Notice.error(l10n.shareFailed(amount))],
      PaymentStatus.refunding => [
        _notice(l10n.payRefunding(amount), Icons.schedule, AppStatus.pending),
      ],
      PaymentStatus.refunded => [
        _notice(
          l10n.payRefunded(amount),
          Icons.check_circle_outline,
          AppStatus.completed,
        ),
      ],
      PaymentStatus.dropped => const <Widget>[],
    };
    if (parts.isEmpty) return const SizedBox();
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.s4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [FormSection(l10n.payTitle), ...parts],
      ),
    );
  }

  List<Widget> _due(
    BuildContext context,
    AppLocalizations l10n,
    String amount,
  ) {
    final label = isFee ? l10n.payFee(amount) : l10n.sendShare(amount);
    return [
      if (_error case final error?) Notice.error(errorText(l10n, error)),
      if (payment.failedBefore) Notice.error(l10n.feeCancelled),
      if (payment.payUntil case final date?)
        _notice(
          l10n.payLastDay(bothDates(context, date)),
          Icons.event_outlined,
          AppStatus.pending,
        ),
      FilledButton(
        onPressed: busy || !payment.canPay ? null : () => _ask(label),
        child: Text(label, textAlign: TextAlign.center),
      ),
    ];
  }

  Widget _notice(String text, IconData icon, AppStatus status) =>
      Notice(text, icon: icon, color: status.color, soft: status.soft);
}
