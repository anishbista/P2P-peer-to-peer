import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/format/money.dart';
import '../../../core/localization/locale_controller.dart';

/// Whether the home screen hides amounts from people nearby. The phone
/// remembers it.
class AmountsHidden extends Notifier<bool> {
  static const _key = 'amounts_hidden';

  @override
  bool build() => ref.watch(sharedPreferencesProvider).getBool(_key) ?? false;

  Future<void> toggle() async {
    state = !state;
    await ref.read(sharedPreferencesProvider).setBool(_key, state);
  }
}

final amountsHiddenProvider = NotifierProvider<AmountsHidden, bool>(
  AmountsHidden.new,
);

const hiddenAmount = 'NPR ••••••';

/// Writes an amount for the home screen, or dots while amounts are hidden.
final homeMoneyProvider = Provider<String Function(String amount)>(
  (ref) => ref.watch(amountsHiddenProvider)
      ? (_) => hiddenAmount
      : (amount) => formatMoney(amount),
);

/// Hour of the phone, for the greeting only. Dates come from the platform.
final hourProvider = Provider<int>((ref) => DateTime.now().hour);
