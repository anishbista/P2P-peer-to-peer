import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';

/// Asks our server to move money. The bank and the wallet are mocks.
class MoneyRepository {
  MoneyRepository(this._api);
  final ApiClient _api;

  /// The lender's share, from their bank to escrow.
  Future<void> sendShare(String pledgeId) =>
      _api.postJson('/api/pledges/$pledgeId/pay/', const {}, true);

  /// The platform fee, from the borrower's wallet.
  Future<void> payFee(String requestId) =>
      _api.postJson('/api/borrow-requests/$requestId/pay-fee/', const {}, true);
}

final moneyRepositoryProvider = Provider<MoneyRepository>(
  (ref) => MoneyRepository(ref.watch(apiClientProvider)),
);
