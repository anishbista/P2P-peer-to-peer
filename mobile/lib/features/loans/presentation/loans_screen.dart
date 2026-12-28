import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/dates.dart';
import '../../../core/format/money.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/form_fields.dart';
import '../../../core/widgets/notice.dart';
import '../../../core/widgets/part_bar.dart';
import '../../../core/widgets/sheet_page.dart';
import '../../../l10n/app_localizations.dart';
import '../../requests/presentation/labels.dart' show purposeText;
import '../../payment_account/presentation/before_payment.dart';
import '../../registration/presentation/error_text.dart';
import '../../requests/presentation/requests_page.dart';
import '../data/loans_repository.dart';
import '../domain/loans.dart';
import 'labels.dart';
import 'loan_tile.dart';
import 'money_lines.dart';

const _icon = Icons.payments_outlined;

/// "My loans": what a borrower owes.
class LoansScreen extends ConsumerWidget {
  const LoansScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(loansProvider),
        icon: _icon,
        title: l10n.myLoans,
        onRetry: () => ref.invalidate(loansProvider),
        data: (loans) => SheetPage(
          hero: PageHeading(
            icon: _icon,
            title: l10n.myLoans,
            help: l10n.myLoansHelp,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (loans.isEmpty)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.s6),
                  child: Text(l10n.noMyLoans, textAlign: TextAlign.center),
                ),
              for (final loan in loans) _tile(context, l10n, loan),
            ],
          ),
        ),
      ),
    );
  }

  Widget _tile(BuildContext context, AppLocalizations l10n, MyLoan loan) {
    final status = loanText(l10n, loan);
    return LoanTile(
      icon: _icon,
      title: purposeText(l10n, loan.purpose),
      amount: formatMoney(loan.amount),
      help: switch (loan.next) {
        final next? => l10n.nextPaymentLine(
          formatMoney(next.amount),
          bothDates(context, next.dueDate),
        ),
        null => null,
      },
      badge: status.badge,
      colour: status.colour,
      onTap: () => openPage(context, LoanScreen(id: loan.id)),
    );
  }
}

/// One loan: the next payment, paying everything back, and all payments.
class LoanScreen extends ConsumerStatefulWidget {
  const LoanScreen({super.key, required this.id});
  final String id;

  @override
  ConsumerState<LoanScreen> createState() => _LoanScreenState();
}

class _LoanScreenState extends ConsumerState<LoanScreen> {
  bool _busy = false;
  Object? _error;

  void _lookAgain() => ref.invalidate(loanProvider(widget.id));

  Future<void> _run(Future<void> Function(LoansActions all) call) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await call(ref.read(loansActionsProvider));
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<bool> _sure(String amount, String body) {
    final l10n = AppLocalizations.of(context);
    return confirmPayment(
      context,
      ref,
      title: l10n.payQuestion(amount),
      body: body,
      yes: l10n.payYes,
    );
  }

  Future<void> _pay(NextPayment next) => _run((all) async {
    final l10n = AppLocalizations.of(context);
    if (await _sure(formatMoney(next.amount), l10n.payInstalmentBody)) {
      await all.pay(widget.id, next.number);
    }
  });

  /// First asks what it costs today, then whether to pay it.
  Future<void> _payOff() => _run((all) async {
    final l10n = AppLocalizations.of(context);
    final payoff = await all.payoff(widget.id);
    if (!mounted) return;
    final sure = await _sure(
      formatMoney(payoff.amount),
      l10n.payOffBody(
        formatMoney(payoff.principal),
        formatMoney(payoff.interest),
      ),
    );
    if (sure) await all.payOff(widget.id, payoff.amount);
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return RequestsPage(
      body: Loaded(
        value: ref.watch(loanProvider(widget.id)),
        icon: _icon,
        title: l10n.loanTitle,
        onRetry: _lookAgain,
        data: (loan) {
          final status = loanText(l10n, loan);
          return SheetPage(
            hero: PageHeading(
              icon: _icon,
              title: status.badge,
              help: status.help,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: _parts(l10n, loan),
            ),
          );
        },
      ),
    );
  }

  List<Widget> _parts(AppLocalizations l10n, MyLoan loan) {
    final paid = toPaisa(loan.paid) ?? BigInt.zero;
    final left = toPaisa(loan.left) ?? BigInt.zero;
    return [
      if (loan.status != LoanStatus.closed) ...[
        if (loan.instalments.isEmpty)
          Notice(
            l10n.loanTableNotReady,
            icon: Icons.schedule,
            color: AppColors.warning,
            soft: AppColors.warningSoft,
          )
        else
          Padding(
            padding: const EdgeInsets.only(bottom: AppSpacing.s4),
            child: PartBar(
              part: paid,
              whole: paid + left,
              label: l10n.paidBackPart(
                formatMoney(loan.paid),
                formatMoney(loan.left),
              ),
            ),
          ),
      ],
      if (loan.underWay case final amount?) ...[
        Notice(
          l10n.payAsked(formatMoney(amount)),
          icon: Icons.schedule,
          color: AppColors.warning,
          soft: AppColors.warningSoft,
        ),
        OutlinedButton(
          onPressed: _busy ? null : _lookAgain,
          child: Text(l10n.lookAgain),
        ),
        const SizedBox(height: AppSpacing.s4),
      ] else if (loan.next case final next?)
        ..._next(l10n, loan, next),
      if (_error case final error?) Notice.error(errorText(l10n, error)),
      if (loan.payments.isNotEmpty) ...[
        FormSection(l10n.paymentHistory),
        MoneyLines([
          for (final payment in loan.payments)
            (
              title: switch (payment.number) {
                final number? => l10n.instalmentNumber(number),
                null => l10n.wholeRest,
              },
              help:
                  '${bothDates(context, payment.paidOn)}\n'
                  '${l10n.ofThisInterest(formatMoney(payment.interest))}',
              amount: formatMoney(payment.amount),
              badge: null,
            ),
        ]),
      ],
      if (loan.instalments.isNotEmpty) ...[
        FormSection(l10n.allInstalments),
        MoneyLines([
          for (final item in loan.instalments)
            (
              title: l10n.instalmentNumber(item.number),
              help: bothDates(context, item.dueDate),
              amount: formatMoney(item.amount),
              badge: instalmentText(l10n, item.state),
            ),
        ]),
      ],
      FormSection(l10n.loanTitle),
      DetailCard([
        (l10n.loanAmount, formatMoney(loan.amount)),
        (l10n.purposeLabel, purposeText(l10n, loan.purpose)),
        (l10n.yearlyRate, formatPercent(loan.ratePct)),
        (l10n.loanLength, l10n.monthsCount(loan.termMonths)),
        (l10n.paidOutOn, bothDates(context, loan.paidOutOn)),
        if (loan.closedOn case final date?)
          (l10n.closedOn, bothDates(context, date)),
      ]),
    ];
  }

  List<Widget> _next(AppLocalizations l10n, MyLoan loan, NextPayment next) => [
    FormSection(l10n.nextPayment),
    if (loan.failedBefore) Notice.error(l10n.paymentFailedBefore),
    if (next.isLate)
      Notice(
        l10n.paymentLate(bothDates(context, next.dueDate)),
        icon: Icons.event_outlined,
        color: AppColors.warning,
        soft: AppColors.warningSoft,
      ),
    DetailCard([
      (l10n.instalmentNumber(next.number), formatMoney(next.amount)),
      (l10n.dueDate, bothDates(context, next.dueDate)),
    ]),
    if (next.canPay)
      FilledButton(
        onPressed: _busy ? null : () => _pay(next),
        child: Text(
          l10n.payNow(formatMoney(next.amount)),
          textAlign: TextAlign.center,
        ),
      )
    else
      Notice(
        l10n.paymentOpensOn(bothDates(context, next.opensOn)),
        icon: Icons.event_outlined,
      ),
    const SizedBox(height: AppSpacing.s4),
    if (loan.canPayOff || loan.paysOffFrom != null) ...[
      FormSection(l10n.payOffTitle),
      Padding(
        padding: const EdgeInsets.only(bottom: AppSpacing.s3),
        child: Text(l10n.payOffHelp),
      ),
    ],
    if (loan.canPayOff)
      OutlinedButton(
        onPressed: _busy ? null : _payOff,
        child: Text(l10n.payOffAsk, textAlign: TextAlign.center),
      )
    else if (loan.paysOffFrom case final date?)
      Notice(
        l10n.payOffFrom(bothDates(context, date)),
        icon: Icons.event_outlined,
      ),
    const SizedBox(height: AppSpacing.s4),
  ];
}
