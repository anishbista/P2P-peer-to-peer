import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../money/data/money_repository.dart';
import '../../registration/data/registration_controller.dart';
import '../domain/my_limit.dart';
import '../domain/requests.dart';

/// One method per endpoint of /api/borrow-requests/ and /api/lend-requests/.
class RequestsRepository {
  RequestsRepository(this._api);
  final ApiClient _api;

  static const _borrow = '/api/borrow-requests';
  static const _lend = '/api/lend-requests';

  Future<BorrowLimits> borrowLimits() async =>
      BorrowLimits.fromJson(await _api.getJson('$_borrow/limits/'));

  /// Null: never checked, or the check is out of date.
  Future<MyLimit?> myLimit() async =>
      _limit(await _api.getJson('$_borrow/my-limit/'));

  Future<MyLimit?> checkMyLimit() async =>
      _limit(await _api.postJson('$_borrow/my-limit/', {'consent': true}));

  MyLimit? _limit(Map<String, dynamic> json) => switch (json['limit']) {
    final Map<String, dynamic> limit => MyLimit.fromJson(limit),
    _ => null,
  };

  Future<LendLimits> lendLimits() async =>
      LendLimits.fromJson(await _api.getJson('$_lend/limits/'));

  Future<LoanPreview> preview(BorrowDraft draft) async => LoanPreview.fromJson(
    await _api.postJson('$_borrow/preview/', {
      'amount': draft.amount,
      'term_months': draft.termMonths,
    }),
  );

  Future<BorrowRequest> askToBorrow(BorrowDraft draft) async =>
      BorrowRequest.fromJson(
        await _api.postJson('$_borrow/', draft.toJson(), true),
      );

  Future<LendRequest> askToLend(LendDraft draft) async => LendRequest.fromJson(
    await _api.postJson('$_lend/', draft.toJson(), true),
  );

  Future<List<BorrowRequest>> borrowRequests() async => [
    for (final item in (await _api.getJson('$_borrow/'))['results'] as List)
      BorrowRequest.fromJson(item as Map<String, dynamic>),
  ];

  Future<List<LendRequest>> lendRequests() async => [
    for (final item in (await _api.getJson('$_lend/'))['results'] as List)
      LendRequest.fromJson(item as Map<String, dynamic>),
  ];

  /// [kind] is "borrow" or "lend", as in a message.
  Future<MyRequest> request(String kind, String id) async => switch (kind) {
    'borrow' => BorrowRequest.fromJson(await _api.getJson('$_borrow/$id/')),
    _ => LendRequest.fromJson(await _api.getJson('$_lend/$id/')),
  };

  /// Answers the open question of our team.
  Future<MyRequest> sendAnswer(
    MyRequest request,
    String text,
    List<String> filePaths,
  ) async => _parse(
    request,
    await _api.postForm(
      '${_path(request)}/answer/',
      {'text': text},
      filesAs: 'files',
      filePaths: filePaths,
    ),
  );

  Future<MyRequest> cancel(MyRequest request) async =>
      _parse(request, await _api.postJson('${_path(request)}/cancel/'));

  /// Finishes the checks after a service did not answer.
  Future<MyRequest> retry(MyRequest request) async => _parse(
    request,
    await _api.postJson('${_path(request)}/retry/', const {}, true),
  );

  String _path(MyRequest request) => switch (request) {
    BorrowRequest() => '$_borrow/${request.id}',
    LendRequest() => '$_lend/${request.id}',
  };

  MyRequest _parse(MyRequest old, Map<String, dynamic> json) => switch (old) {
    BorrowRequest() => BorrowRequest.fromJson(json),
    LendRequest() => LendRequest.fromJson(json),
  };
}

final requestsRepositoryProvider = Provider<RequestsRepository>(
  (ref) => RequestsRepository(ref.watch(apiClientProvider)),
);

Future<T> _ask<T>(Ref ref, Future<T> Function(RequestsRepository) call) =>
    signedIn(ref, () => call(ref.read(requestsRepositoryProvider)));

/// The same for a button on a screen.
final requestsActionsProvider = Provider<RequestsActions>(RequestsActions.new);

class RequestsActions {
  RequestsActions(this._ref);
  final Ref _ref;

  /// The list and the limits are read again after anything was sent.
  Future<T> send<T>(Future<T> Function(RequestsRepository) call) async {
    try {
      return await _ask(_ref, call);
    } finally {
      _ref
        ..invalidate(myRequestsProvider)
        ..invalidate(borrowLimitsProvider)
        ..invalidate(lendLimitsProvider);
    }
  }

  /// Pays the platform fee. Reads the request again afterwards, because the
  /// bank often answers at once.
  Future<MyRequest> payFee(String requestId) => send((repository) async {
    await _ref.read(moneyRepositoryProvider).payFee(requestId);
    return repository.request('borrow', requestId);
  });

  /// Only after the user agreed to the check.
  Future<void> checkMyLimit() async {
    await _ask(_ref, (repository) => repository.checkMyLimit());
    _ref.invalidate(myLimitProvider);
  }

  Future<LoanPreview> preview(BorrowDraft draft) =>
      _ask(_ref, (repository) => repository.preview(draft));
}

final borrowLimitsProvider = FutureProvider.autoDispose<BorrowLimits>(
  (ref) => _ask(ref, (repository) => repository.borrowLimits()),
  retry: (_, _) => null,
);

/// Null: the user has not checked it, or has to check again.
final myLimitProvider = FutureProvider.autoDispose<MyLimit?>(
  (ref) => _ask(ref, (repository) => repository.myLimit()),
  retry: (_, _) => null,
);

final lendLimitsProvider = FutureProvider.autoDispose<LendLimits>(
  (ref) => _ask(ref, (repository) => repository.lendLimits()),
  retry: (_, _) => null,
);

/// Both kinds together, newest first.
final myRequestsProvider = FutureProvider.autoDispose<List<MyRequest>>(
  (ref) => _ask(ref, (repository) async {
    final all = <MyRequest>[
      ...await repository.borrowRequests(),
      ...await repository.lendRequests(),
    ];
    // Keeps the server's order for requests of the same day.
    final order = {for (final (index, item) in all.indexed) item.id: index};
    return all..sort((a, b) {
      final byDate = b.askedOn.compareTo(a.askedOn);
      return byDate != 0 ? byDate : order[a.id]!.compareTo(order[b.id]!);
    });
  }),
  retry: (_, _) => null,
);

/// One request, opened from a message.
final requestProvider = FutureProvider.autoDispose
    .family<MyRequest, (String kind, String id)>(
      (ref, about) =>
          _ask(ref, (repository) => repository.request(about.$1, about.$2)),
      retry: (_, _) => null,
    );
