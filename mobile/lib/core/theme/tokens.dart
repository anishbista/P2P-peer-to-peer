// Generated from docs/DESIGN.md — keep in sync with backend/static/css/tokens.css
import 'package:flutter/material.dart';

abstract final class AppColors {
  static const primary = Color(0xFF2563EB);
  static const surface = Color(0xFFFFFFFF);
  static const text = Color(0xFF111827);
  static const muted = Color(0xFF6B7280);
  static const success = Color(0xFF16A34A);
  static const warning = Color(0xFFD97706);
  static const danger = Color(0xFFDC2626);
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
  static const button = 8.0;
  static const card = 12.0;
}

/// Status names and colours from DESIGN.md.
enum AppStatus {
  pending('Pending', AppColors.warning),
  completed('Completed', AppColors.success),
  failed('Failed', AppColors.danger);

  const AppStatus(this.label, this.color);
  final String label;
  final Color color;
}
