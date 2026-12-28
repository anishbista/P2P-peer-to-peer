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
import '../../agreements/presentation/agreement_screen.dart';
import '../../loans/presentation/loans_screen.dart';
import '../../market/presentation/browse_screen.dart';
import '../../money/presentation/payment_card.dart';
import '../../registration/presentation/error_text.dart';
import '../data/requests_repository.dart';
import '../domain/requests.dart';
import 'answer_form.dart';
import 'labels.dart';
import 'requests_page.dart';

/// One request: where it is, why, its numbers, and what the user can do.
class RequestScreen extends ConsumerStatefulWidget {
  const RequestScreen({super.key, required this.request});
  final MyRequest request;

  @override
  ConsumerState<RequestScreen> createState() => _RequestScreenState();
}

class _RequestScreenState extends ConsumerState<RequestScreen> {
  late MyRequest _request = widget.request;
  bool _busy = false;
  Object? _error;

  Future<void> _refresh() =>
      _run((repository) => repository.request('borrow', _request.id));

  Future<void> _run(
    Future<MyRequest> Function(RequestsRepository repository) call,
  ) => _show(() => ref.read(requestsActionsProvider).send(call));

  Future<void> _show(Future<MyRequest> Function() call) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final request = await call();
      if (mounted) setState(() => _request = request);
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _cancel() async {
    final l10n = AppLocalizations.of(context);
    final sure = await confirm(
      context,
      title: l10n.cancelTitle,
      body: _request is LendRequest ? l10n.cancelLendBody : l10n.cancelBody,
      no: l10n.keepRequest,
      yes: l10n.cancelRequest,
    );
    if (sure && mounted) {
      await _run((repository) => repository.cancel(_request));
    }
  }

  Future<void> _seeLoans(MyRequest request) async {
    await openPage(context, SuggestionsScreen(lendRequestId: request.id));
    // A pledge changes what is left.
    if (mounted) await _run((all) => all.request('lend', request.id));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final request = _request;
    final status = statusText(l10n, request);
    return RequestsPage(
      body: SheetPage(
        hero: PageHeading(
          icon: switch (status.colour) {
            AppStatus.completed => Icons.check,
            AppStatus.failed => Icons.close,
            AppStatus.pending => Icons.hourglass_top,
            AppStatus.muted => Icons.remove,
          },
          title: status.title,
          help: status.help,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (request case BorrowRequest(
              status: BorrowStatus.listed,
              :final approvedLimit?,
            ))
              Notice(
                l10n.canBorrowUpTo(formatRoundMoney(approvedLimit)),
                icon: Icons.check_circle_outline,
                color: AppColors.success,
                soft: AppColors.successSoft,
              ),
            if (request case BorrowRequest(
              status: BorrowStatus.listed || BorrowStatus.signing,
              :final pledged?,
            ))
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s4),
                child: PartBar(
                  part: toPaisa(pledged)!,
                  whole: toPaisa(request.amount)!,
                  label: l10n.pledgedPart(
                    formatRoundMoney(pledged),
                    formatRoundMoney(request.amount),
                  ),
                ),
              ),
            if (request case BorrowRequest(:final status, agreement: final id?))
              AgreementButton(id: id, stage: status, onReturn: _refresh),
            if (request case BorrowRequest(status: BorrowStatus.paidOut))
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s4),
                child: FilledButton(
                  onPressed: () =>
                      openPage(context, LoanScreen(id: request.id)),
                  child: Text(l10n.seeLoan),
                ),
              ),
            if (request case BorrowRequest(feePayment: final payment?))
              PaymentCard(
                payment: payment,
                isFee: true,
                busy: _busy,
                onPay: () => _show(
                  () => ref.read(requestsActionsProvider).payFee(request.id),
                ),
                onLookAgain: _refresh,
              ),
            if (request case LendRequest(status: LendStatus.open))
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s4),
                child: FilledButton(
                  onPressed: _busy ? null : () => _seeLoans(request),
                  child: Text(l10n.suggestedLoans),
                ),
              ),
            if (request.openQuestion case final question?)
              AnswerForm(
                question: question,
                busy: _busy,
                error: _error,
                onSend: (text, files) => _run(
                  (repository) => repository.sendAnswer(request, text, files),
                ),
              ),
            if (request.reasons.isNotEmpty) ...[
              FormSection(l10n.reasonsTitle),
              for (final reason in request.reasons)
                Notice(
                  reasonText(l10n, reason),
                  icon: Icons.info_outline,
                  color: status.colour.color,
                  soft: status.colour.soft,
                ),
            ],
            FormSection(switch (request) {
              BorrowRequest() => l10n.borrowRequestName,
              LendRequest() => l10n.lendRequestName,
            }),
            DetailCard(switch (request) {
              BorrowRequest() => _borrowRows(l10n, request),
              LendRequest() => _lendRows(l10n, request),
            }),
            for (final question in request.questions)
              if (question.answer.isNotEmpty) ...[
                FormSection(l10n.questionTitle),
                AnsweredCard(question),
              ],
            // An error of the answer shows beside the answer.
            if (_error != null && request.openQuestion == null)
              Notice.error(errorText(l10n, _error!)),
            if (request.isUnfinished)
              Padding(
                padding: const EdgeInsets.only(bottom: AppSpacing.s2),
                child: FilledButton(
                  onPressed: _busy
                      ? null
                      : () => _run((repository) => repository.retry(request)),
                  child: Text(l10n.retryButton),
                ),
              ),
            if (request.canCancel)
              TextButton(
                onPressed: _busy ? null : _cancel,
                style: TextButton.styleFrom(foregroundColor: AppColors.danger),
                child: Text(l10n.cancelRequest),
              ),
          ],
        ),
      ),
    );
  }

  /// Only when our team approved less.
  List<(String, String)> _asked(AppLocalizations l10n, MyRequest request) => [
    if (request.askedAmount != request.amount)
      (l10n.askedAmount, formatMoney(request.askedAmount)),
  ];

  List<(String, String)> _borrowRows(
    AppLocalizations l10n,
    BorrowRequest request,
  ) => [
    ..._asked(l10n, request),
    (l10n.loanAmount, formatMoney(request.amount)),
    (l10n.loanLength, l10n.monthsCount(request.termMonths)),
    (l10n.purposeLabel, purposeText(l10n, request.purpose)),
    if (request.monthlyAmount case final monthly?)
      (l10n.monthlyPayment, formatMoney(monthly)),
    if (request.ratePct case final rate?)
      (l10n.yearlyRate, formatPercent(rate)),
    if (request.totalInterest case final interest?)
      (l10n.totalInterest, formatMoney(interest)),
    (l10n.platformFee, formatMoney(request.fee)),
    if (request.grade case final grade? when grade != 'NEW')
      (l10n.gradeLabel, grade),
    (l10n.askedOn, bothDates(context, request.askedOn)),
    if (request case BorrowRequest(
      status: BorrowStatus.listed,
      openUntil: final date?,
    ))
      (l10n.openUntil, bothDates(context, date)),
  ];

  List<(String, String)> _lendRows(
    AppLocalizations l10n,
    LendRequest request,
  ) => [
    ..._asked(l10n, request),
    (l10n.amountLabel, formatMoney(request.amount)),
    if (request.status == LendStatus.open)
      (l10n.lendLeft, formatMoney(request.left)),
    (l10n.lowestGrade, gradeOptions(l10n)[request.lowestGrade]!),
    (l10n.longestLoan, l10n.monthsCount(request.longestTermMonths)),
    (l10n.askedOn, bothDates(context, request.askedOn)),
    if (request.openUntil case final date?)
      (l10n.openUntil, bothDates(context, date)),
  ];
}
