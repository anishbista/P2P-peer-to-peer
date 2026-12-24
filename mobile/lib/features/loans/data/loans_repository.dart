import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../registration/data/registration_controller.dart';
import '../../requests/data/requests_repository.dart';
import '../domain/loans.dart';

/// One method per endpoint of /api/loans/ and /api/lender/portfolio/.
class LoansRepository {
  LoansRepository(this._api);
  final ApiClient _api;

  Future<List<MyLoan>> loans() async => [
    for (final item in (await _api.getJson('/api/loans/'))['results'] as List)
      MyLoan.fromJson(item as Map<String, dynamic>),
  ];

  Future<MyLoan> loan(String id) async =>
      MyLoan.fromJson(await _api.getJson('/api/loans/$id/'));

  /// The next instalment, from the borrower's bank account (a mock).
  Future<void> pay(String id, int number) =>
      _api.postJson('/api/loans/$id/pay/', {'number': number}, true);

  /// What it costs to pay everything back today.
  Future<Payoff> payoff(String id) async =>
      Payoff.fromJson(await _api.getJson('/api/loans/$id/payoff/'));

  /// [amount] is what the borrower saw. The server refuses another one.
  Future<void> payOff(String id, String amount) =>
      _api.postJson('/api/loans/$id/payoff/', {'amount': amount}, true);

  Future<Portfolio> portfolio() async =>
      Portfolio.fromJson(await _api.getJson('/api/lender/portfolio/'));

  Future<LentLoan> lent(String pledgeId) async =>
      LentLoan.fromJson(await _api.getJson('/api/lender/portfolio/$pledgeId/'));
}

final loansRepositoryProvider = Provider<LoansRepository>(
  (ref) => LoansRepository(ref.watch(apiClientProvider)),
);

Future<T> _ask<T>(Ref ref, Future<T> Function(LoansRepository) call) =>
    signedIn(ref, () => call(ref.read(loansRepositoryProvider)));

final loansActionsProvider = Provider<LoansActions>(LoansActions.new);

class LoansActions {
  LoansActions(this._ref);
  final Ref _ref;

  Future<Payoff> payoff(String id) => _ask(_ref, (all) => all.payoff(id));

  Future<void> pay(String id, int number) =>
      _send(id, (all) => all.pay(id, number));

  Future<void> payOff(String id, String amount) =>
      _send(id, (all) => all.payOff(id, amount));

  /// The loan is read again afterwards, also after an error. The bank often
  /// answers at once.
  Future<void> _send(
    String id,
    Future<void> Function(LoansRepository) call,
  ) async {
    try {
      await _ask(_ref, call);
    } finally {
      _ref
        ..invalidate(loansProvider)
        ..invalidate(loanProvider(id))
        ..invalidate(borrowLimitsProvider);
    }
  }
}

/// The loans of a borrower, newest first.
final loansProvider = FutureProvider.autoDispose<List<MyLoan>>(
  (ref) => _ask(ref, (all) => all.loans()),
  retry: (_, _) => null,
);

final loanProvider = FutureProvider.autoDispose.family<MyLoan, String>(
  (ref, id) => _ask(ref, (all) => all.loan(id)),
  retry: (_, _) => null,
);

final portfolioProvider = FutureProvider.autoDispose<Portfolio>(
  (ref) => _ask(ref, (all) => all.portfolio()),
  retry: (_, _) => null,
);

/// One loan of a lender, by the id of the pledge.
final lentLoanProvider = FutureProvider.autoDispose.family<LentLoan, String>(
  (ref, id) => _ask(ref, (all) => all.lent(id)),
  retry: (_, _) => null,
);
