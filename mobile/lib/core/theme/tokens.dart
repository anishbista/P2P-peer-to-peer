// Generated from docs/DESIGN.md — keep in sync with backend/static/css/tokens.css
import 'package:flutter/material.dart';

abstract final class AppColors {
  static const primary = Color(0xFF0B5D57);
  static const primaryDark = Color(0xFF084641);
  static const primarySoft = Color(0xFFDCEEEA);
  static const night = Color(0xFF062F33);
  static const nightHigh = Color(0xFF0C4A4A);
  static const copper = Color(0xFFE9A06B);
  static const copperDeep = Color(0xFFA9562A);
  static const surface = Color(0xFFFFFFFF);
  static const background = Color(0xFFF1F5F4);
  static const border = Color(0xFFD3DFDC);
  static const borderStrong = Color(0xFF8BA39F);
  static const text = Color(0xFF0E2426);
  static const muted = Color(0xFF536967);
  static const mutedSoft = Color(0xFFE3EAE8);
  static const success = Color(0xFF1B7443);
  static const successSoft = Color(0xFFDDF2E5);
  static const warning = Color(0xFF8A5208);
  static const warningSoft = Color(0xFFFBEFD3);
  static const danger = Color(0xFFB4232F);
  static const dangerSoft = Color(0xFFFBE5E5);
}

abstract final class AppSpacing {
  static const s1 = 4.0;
  static const s2 = 8.0;
  static const s3 = 12.0;
  static const s4 = 16.0;
  static const s5 = 24.0;
  static const s6 = 32.0;
}

abstract final class AppRadius {
  /// Half the height of a button or field, so one line looks like a pill.
  static const button = 26.0;
  static const notice = 16.0;
  static const card = 24.0;
  static const sheet = 28.0;
}

/// Both families contain Latin and Devanagari.
abstract final class AppFonts {
  static const heading = 'Martel';
  static const body = 'Mukta';
}

/// Status names and colours from DESIGN.md.
enum AppStatus {
  pending('Pending', AppColors.warning, AppColors.warningSoft),
  completed('Completed', AppColors.success, AppColors.successSoft),
  failed('Failed', AppColors.danger, AppColors.dangerSoft),
  muted('Closed', AppColors.muted, AppColors.mutedSoft);

  const AppStatus(this.label, this.color, this.soft);
  final String label;
  final Color color;
  final Color soft;
}
