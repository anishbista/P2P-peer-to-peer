// Generated from docs/DESIGN.md — keep in sync with backend/static/css/tokens.css
import 'package:flutter/material.dart';

/// The same in both looks. The other colours are in look.dart.
abstract final class AppColors {
  static const surface = Color(0xFFFFFFFF);
  static const success = Color(0xFF1B7443);
  static const successSoft = Color(0xFFDDF2E5);
  static const warning = Color(0xFF8A5208);
  static const warningSoft = Color(0xFFFBEFD3);
  static const danger = Color(0xFFB4232F);
  static const dangerSoft = Color(0xFFFBE5E5);

  /// A status that is over or has not started.
  static const over = Color(0xFF536967);
  static const overSoft = Color(0xFFE3EAE8);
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

/// Status names and colours from DESIGN.md.
enum AppStatus {
  pending('Pending', AppColors.warning, AppColors.warningSoft),
  completed('Completed', AppColors.success, AppColors.successSoft),
  failed('Failed', AppColors.danger, AppColors.dangerSoft),
  muted('Closed', AppColors.over, AppColors.overSoft);

  const AppStatus(this.label, this.color, this.soft);
  final String label;
  final Color color;
  final Color soft;
}
