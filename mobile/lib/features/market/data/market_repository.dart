import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../money/data/money_repository.dart';
import '../../registration/data/registration_controller.dart';
import '../../requests/data/requests_repository.dart';
import '../domain/market.dart';

/// One method per endpoint of /api/listings/ and /api/pledges/.
class MarketRepository {
  MarketRepository(this._api);
  final ApiClient _api;

  Future<Listings> listings(ListingFilter filter) async {
    final query = Uri(
      queryParameters: {
        'lowest_grade': ?filter.lowestGrade,
        'most': ?filter.most,
        'longest': ?filter.longest?.toString(),
      },
    ).query;
    return Listings.fromJson(
      await _api.getJson('/api/listings/${query.isEmpty ? '' : '?$query'}'),
    );
  }

  /// Loans that fit one lend request.
  Future<List<Listing>> matches(String lendRequestId) async => listingsFromJson(
    await _api.getJson('/api/lend-requests/$lendRequestId/matches/'),
  );

  Future<ListingDetail> listing(String id) async =>
      ListingDetail.fromJson(await _api.getJson('/api/listings/$id/'));

  /// The lender has confirmed that they can lose all of this money.
  Future<Pledge> pledge(String listingId, String amount) async =>
      Pledge.fromJson(
        await _api.postJson('/api/listings/$listingId/pledges/', {
          'amount': amount,
          'accepts_risk': true,
        }, true),
      );

  Future<List<Pledge>> pledges() async => [
    for (final item in (await _api.getJson('/api/pledges/'))['results'] as List)
      Pledge.fromJson(item as Map<String, dynamic>),
  ];

  Future<Pledge> pledgeById(String id) async =>
      Pledge.fromJson(await _api.getJson('/api/pledges/$id/'));

  Future<Pledge> cancel(String id) async =>
      Pledge.fromJson(await _api.postJson('/api/pledges/$id/cancel/'));
}

final marketRepositoryProvider = Provider<MarketRepository>(
  (ref) => MarketRepository(ref.watch(apiClientProvider)),
);

Future<T> _ask<T>(Ref ref, Future<T> Function(MarketRepository) call) =>
    signedIn(ref, () => call(ref.read(marketRepositoryProvider)));

final marketActionsProvider = Provider<MarketActions>(MarketActions.new);

class MarketActions {
  MarketActions(this._ref);
  final Ref _ref;

  /// Sends the lender's share. Reads the pledge again afterwards, because the
  /// bank often answers at once.
  Future<Pledge> sendShare(String pledgeId) => send((repository) async {
    await _ref.read(moneyRepositoryProvider).sendShare(pledgeId);
    return repository.pledgeById(pledgeId);
  });

  /// Everything that shows amounts is read again after anything was sent, also
  /// after an error: someone else can have changed the loan.
  Future<T> send<T>(Future<T> Function(MarketRepository) call) async {
    try {
      return await _ask(_ref, call);
    } finally {
      _ref
        ..invalidate(listingsProvider)
        ..invalidate(matchesProvider)
        ..invalidate(listingProvider)
        ..invalidate(pledgesProvider)
        ..invalidate(myRequestsProvider)
        ..invalidate(lendLimitsProvider);
    }
  }
}

final listingsProvider = FutureProvider.autoDispose
    .family<Listings, ListingFilter>(
      (ref, filter) => _ask(ref, (repository) => repository.listings(filter)),
      retry: (_, _) => null,
    );

final matchesProvider = FutureProvider.autoDispose
    .family<List<Listing>, String>(
      (ref, id) => _ask(ref, (repository) => repository.matches(id)),
      retry: (_, _) => null,
    );

final listingProvider = FutureProvider.autoDispose
    .family<ListingDetail, String>(
      (ref, id) => _ask(ref, (repository) => repository.listing(id)),
      retry: (_, _) => null,
    );

/// Newest first.
final pledgesProvider = FutureProvider.autoDispose<List<Pledge>>(
  (ref) => _ask(ref, (repository) => repository.pledges()),
  retry: (_, _) => null,
);

/// One pledge, opened from a message.
final pledgeProvider = FutureProvider.autoDispose.family<Pledge, String>(
  (ref, id) => _ask(ref, (repository) => repository.pledgeById(id)),
  retry: (_, _) => null,
);
