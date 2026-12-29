import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../localization/locale_controller.dart';

/// The two looks a user can choose from. docs/DESIGN.md describes both; the
/// portal has the same ones in backend/static/css/.
enum AppLook { danphe, blue }

/// Everything that differs between the looks. Read it with `context.look`.
/// What is the same in both is in tokens.dart.
class Look extends ThemeExtension<Look> {
  const Look({
    required this.isWoven,
    required this.headingFont,
    required this.bodyFont,
    required this.primary,
    required this.primaryDark,
    required this.primarySoft,
    required this.link,
    required this.night,
    required this.nightHigh,
    required this.cardHigh,
    required this.copper,
    required this.copperDeep,
    required this.background,
    required this.border,
    required this.borderStrong,
    required this.text,
    required this.muted,
    required this.mutedSoft,
  });

  factory Look.of(AppLook look) => switch (look) {
    AppLook.danphe => danphe,
    AppLook.blue => blue,
  };

  static const danphe = Look(
    isWoven: true,
    headingFont: 'Martel',
    bodyFont: 'Mukta',
    primary: Color(0xFF0B5D57),
    primaryDark: Color(0xFF084641),
    primarySoft: Color(0xFFDCEEEA),
    link: Color(0xFF0B5D57),
    night: Color(0xFF062F33),
    nightHigh: Color(0xFF0C4A4A),
    cardHigh: Color(0xFF0B5D57),
    copper: Color(0xFFE9A06B),
    copperDeep: Color(0xFFA9562A),
    background: Color(0xFFF1F5F4),
    border: Color(0xFFD3DFDC),
    borderStrong: Color(0xFF8BA39F),
    text: Color(0xFF0E2426),
    muted: Color(0xFF536967),
    mutedSoft: Color(0xFFE3EAE8),
  );

  static const blue = Look(
    isWoven: false,
    headingFont: 'Figtree',
    bodyFont: 'Figtree',
    primary: Color(0xFF1D1D53),
    primaryDark: Color(0xFF121135),
    primarySoft: Color(0xFFE2E9F7),
    link: Color(0xFF2B65A0),
    night: Color(0xFF161841),
    nightHigh: Color(0xFF22306B),
    cardHigh: Color(0xFF2E4482),
    copper: Color(0xFF64BEE0),
    copperDeep: Color(0xFF2B65A0),
    background: Color(0xFFF5F6FB),
    border: Color(0xFFDDE1ED),
    borderStrong: Color(0xFF858EAA),
    text: Color(0xFF14153A),
    muted: Color(0xFF565D78),
    mutedSoft: Color(0xFFE6E8F1),
  );

  /// The Dhaka weave and the diamond. Without them: soft bands of light, round
  /// dots and rounded squares.
  final bool isWoven;
  final String headingFont;
  final String bodyFont;
  final Color primary;
  final Color primaryDark;
  final Color primarySoft;

  /// Icons, links and bars on light surfaces.
  final Color link;
  final Color night;
  final Color nightHigh;

  /// The lighter end of a dark card.
  final Color cardHigh;

  /// The thread: brand and progress on night. The deep one is for
  /// light surfaces.
  final Color copper;
  final Color copperDeep;
  final Color background;
  final Color border;
  final Color borderStrong;
  final Color text;
  final Color muted;
  final Color mutedSoft;

  /// The small shape of bullets and steps: a diamond or a dot.
  Path bullet(Offset centre, double radius) => isWoven
      ? (Path()..addPolygon([
          centre.translate(0, -radius),
          centre.translate(radius, 0),
          centre.translate(0, radius),
          centre.translate(-radius, 0),
        ], true))
      : (Path()..addOval(Rect.fromCircle(center: centre, radius: radius)));

  @override
  Look copyWith() => this;

  @override
  Look lerp(Look? other, double t) {
    if (other == null || identical(this, other)) return this;
    Color mix(Color a, Color b) => Color.lerp(a, b, t)!;
    final near = t < 0.5 ? this : other;
    return Look(
      isWoven: near.isWoven,
      headingFont: near.headingFont,
      bodyFont: near.bodyFont,
      primary: mix(primary, other.primary),
      primaryDark: mix(primaryDark, other.primaryDark),
      primarySoft: mix(primarySoft, other.primarySoft),
      link: mix(link, other.link),
      night: mix(night, other.night),
      nightHigh: mix(nightHigh, other.nightHigh),
      cardHigh: mix(cardHigh, other.cardHigh),
      copper: mix(copper, other.copper),
      copperDeep: mix(copperDeep, other.copperDeep),
      background: mix(background, other.background),
      border: mix(border, other.border),
      borderStrong: mix(borderStrong, other.borderStrong),
      text: mix(text, other.text),
      muted: mix(muted, other.muted),
      mutedSoft: mix(mutedSoft, other.mutedSoft),
    );
  }
}

extension LookOfContext on BuildContext {
  Look get look => Theme.of(this).extension<Look>()!;
}

/// The chosen look. The phone remembers it; Danphe until someone chooses.
class LookController extends Notifier<AppLook> {
  static const _key = 'look';

  @override
  AppLook build() {
    final name = ref.watch(sharedPreferencesProvider).getString(_key);
    return AppLook.values.asNameMap()[name] ?? AppLook.danphe;
  }

  Future<void> choose(AppLook look) async {
    state = look;
    await ref.read(sharedPreferencesProvider).setString(_key, look.name);
  }
}

final lookProvider = NotifierProvider<LookController, AppLook>(
  LookController.new,
);
