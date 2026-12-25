import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../registration/data/registration_controller.dart';
import '../domain/payment_account.dart';

/// /api/payment-account/. The bank that checks the account is a mock.
class PaymentAccountRepository {
  PaymentAccountRepository(this._api);
  final ApiClient _api;

  static const _path = '/api/payment-account/';

  Future<MyPaymentAccount> mine() async =>
      MyPaymentAccount.fromJson(await _api.getJson(_path));

  /// Adds the account, or puts it in place of the one before.
  Future<MyPaymentAccount> add(String provider, String number) async =>
      MyPaymentAccount.fromJson(
        await _api.postJson(_path, {
          'provider': provider,
          'number': number,
          'consent': true,
        }),
      );
}

final paymentAccountRepositoryProvider = Provider<PaymentAccountRepository>(
  (ref) => PaymentAccountRepository(ref.watch(apiClientProvider)),
);

final paymentAccountProvider = FutureProvider.autoDispose<MyPaymentAccount>(
  (ref) =>
      signedIn(ref, () => ref.read(paymentAccountRepositoryProvider).mine()),
  retry: (_, _) => null,
);

class PaymentAccountActions {
  PaymentAccountActions(this._ref);
  final Ref _ref;

  PaymentAccountRepository get _all =>
      _ref.read(paymentAccountRepositoryProvider);

  /// As the server has it now.
  Future<MyPaymentAccount> mine() => signedIn(_ref, () => _all.mine());

  Future<MyPaymentAccount> add(String provider, String number) async {
    final mine = await signedIn(_ref, () => _all.add(provider, number));
    _ref.invalidate(paymentAccountProvider);
    return mine;
  }
}

final paymentAccountActionsProvider = Provider<PaymentAccountActions>(
  PaymentAccountActions.new,
);
