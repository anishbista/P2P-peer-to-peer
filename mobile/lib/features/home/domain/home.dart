/// What the home screen adds up from the lists of the server. In paisa, never
/// `double`. Interest and instalments always come from the server.
library;

import '../../../core/format/money.dart';
import '../../loans/domain/loans.dart';
import '../../money/domain/payment.dart';
import '../../requests/domain/requests.dart';

BigInt _paisa(String amount) => toPaisa(amount) ?? BigInt.zero;

/// All running loans of a borrower together.
class BorrowSummary {
  const BorrowSummary({
    required this.running,
    required this.hadLoans,
    required this.paid,
    required this.left,
    this.next,
    this.lastPayment,
  });

  factory BorrowSummary.of(List<MyLoan> loans) {
    final running = [
      for (final loan in loans)
        if (loan.status != LoanStatus.closed && !_isLostButPaid(loan)) loan,
    ];
    var paid = BigInt.zero, left = BigInt.zero;
    ({MyLoan loan, NextPayment payment})? next;
    DateTime? last;
    for (final loan in running) {
      paid += _paisa(loan.paid);
      left += _paisa(loan.left);
      // While a payment is on its way there is nothing to pay for this loan.
      if (loan.next case final payment? when loan.underWay == null) {
        if (next == null || payment.dueDate.isBefore(next.payment.dueDate)) {
          next = (loan: loan, payment: payment);
        }
      }
      for (final instalment in loan.instalments) {
        if (last == null || instalment.dueDate.isAfter(last)) {
          last = instalment.dueDate;
        }
      }
    }
    return BorrowSummary(
      running: running,
      hadLoans: loans.isNotEmpty,
      paid: paid,
      left: left,
      next: next,
      lastPayment: last,
    );
  }

  /// Written off, and the borrower paid everything afterwards.
  static bool _isLostButPaid(MyLoan loan) =>
      loan.status == LoanStatus.writtenOff && _paisa(loan.left) == BigInt.zero;

  final List<MyLoan> running;

  /// Also true when all of them are paid back.
  final bool hadLoans;
  final BigInt paid;
  final BigInt left;

  /// The payment with the earliest day.
  final ({MyLoan loan, NextPayment payment})? next;

  /// Day of the very last instalment.
  final DateTime? lastPayment;

  int get percent => percentOf(paid, paid + left);

  /// The first loan with a payment that the bank has not confirmed.
  MyLoan? get onItsWay =>
      running.where((loan) => loan.underWay != null).firstOrNull;

  /// Just after the payout the table of instalments is not there yet.
  bool get isWaitingForTable =>
      running.isNotEmpty && running.every((loan) => loan.instalments.isEmpty);
}

/// How many instalments of a loan need no payment any more.
int instalmentsDone(MyLoan loan) => loan.instalments
    .where(
      (item) =>
          item.state == InstalmentState.paid ||
          item.state == InstalmentState.notNeeded,
    )
    .length;

/// What a lender can expect next, and how much came back.
class LendSummary {
  const LendSummary({
    required this.running,
    this.nextDate,
    this.nextAmount,
    required this.percent,
  });

  factory LendSummary.of(Portfolio portfolio) {
    final running = [
      for (final loan in portfolio.loans)
        if (loan.status != LoanStatus.closed &&
            loan.status != LoanStatus.writtenOff)
          loan,
    ];
    DateTime? date;
    var amount = BigInt.zero;
    for (final loan in running) {
      if ((loan.nextDate, loan.nextAmount) case (final day?, final part?)) {
        if (date == null || day.isBefore(date)) {
          date = day;
          amount = BigInt.zero;
        }
        if (day == date) amount += _paisa(part);
      }
    }
    return LendSummary(
      running: running,
      nextDate: date,
      nextAmount: date == null ? null : fromPaisa(amount),
      percent: backPercent(portfolio.totals),
    );
  }

  final List<LentLoan> running;

  /// The earliest day a borrower should pay, and all parts of that day.
  final DateTime? nextDate;
  final String? nextAmount;
  final int percent;
}

/// How much came back of all that came or should still come.
int backPercent(LentTotals totals) {
  final received = _paisa(totals.received);
  return percentOf(received, received + _paisa(totals.toCome));
}

/// The request to show on the home screen: first one that needs the user,
/// else the newest that is not finished.
MyRequest? openRequest(List<MyRequest> requests, {required bool lending}) {
  final open = [
    for (final request in requests)
      if (switch (request) {
        BorrowRequest(:final status) =>
          !lending &&
              const {
                BorrowStatus.submitted,
                BorrowStatus.inReview,
                BorrowStatus.needsInfo,
                BorrowStatus.listed,
                BorrowStatus.signing,
                BorrowStatus.funding,
              }.contains(status),
        LendRequest(:final status) =>
          lending &&
              const {
                LendStatus.submitted,
                LendStatus.inReview,
                LendStatus.needsInfo,
              }.contains(status),
      })
        request,
  ];
  return open.where(_needsUser).firstOrNull ?? open.firstOrNull;
}

bool _needsUser(MyRequest request) =>
    request.isUnfinished ||
    request.openQuestion != null ||
    switch (request) {
      BorrowRequest(status: BorrowStatus.signing) => true,
      BorrowRequest(
        status: BorrowStatus.funding,
        feePayment: Payment(status: PaymentStatus.due),
      ) =>
        true,
      _ => false,
    };
