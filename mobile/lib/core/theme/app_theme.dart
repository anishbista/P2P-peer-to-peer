import 'package:flutter/material.dart';

import 'look.dart';
import 'tokens.dart';

/// Figtree has no Devanagari, so Nepali always comes from Mukta there.
const _devanagari = ['Mukta'];

/// The same shapes and sizes for both looks; colours and fonts from [look].
ThemeData buildAppTheme(Look look) {
  const buttonPadding = EdgeInsets.symmetric(
    horizontal: AppSpacing.s4,
    vertical: AppSpacing.s3,
  );
  const buttonSize = Size(64, 52);
  final buttonShape = RoundedRectangleBorder(
    borderRadius: BorderRadius.circular(AppRadius.button),
  );
  OutlineInputBorder fieldBorder(Color color, [double width = 1]) =>
      OutlineInputBorder(
        borderRadius: BorderRadius.circular(AppRadius.button),
        borderSide: BorderSide(color: color, width: width),
      );
  TextStyle heading(double size) => TextStyle(
    fontFamily: look.headingFont,
    fontFamilyFallback: _devanagari,
    fontSize: size,
    fontWeight: FontWeight.w700,
    height: 1.4,
    color: look.text,
  );
  TextStyle body(
    double size, [
    FontWeight weight = FontWeight.w400,
    Color? color,
  ]) => TextStyle(
    fontFamily: look.bodyFont,
    fontFamilyFallback: _devanagari,
    fontSize: size,
    fontWeight: weight,
    height: 1.5,
    letterSpacing: 0,
    color: color ?? look.text,
  );
  final label = body(16, FontWeight.w600);

  return ThemeData(
    useMaterial3: true,
    fontFamily: look.bodyFont,
    fontFamilyFallback: _devanagari,
    extensions: [look],
    scaffoldBackgroundColor: look.background,
    colorScheme: ColorScheme.fromSeed(
      seedColor: look.primary,
      primary: look.primary,
      primaryContainer: look.primarySoft,
      surface: AppColors.surface,
      onSurface: look.text,
      onSurfaceVariant: look.muted,
      outline: look.borderStrong,
      outlineVariant: look.border,
      error: AppColors.danger,
    ),
    textTheme: TextTheme(
      displaySmall: body(40, FontWeight.w700).copyWith(height: 1.3),
      headlineMedium: heading(26),
      headlineSmall: heading(22),
      titleLarge: heading(18),
      titleMedium: label,
      bodyLarge: body(16),
      bodyMedium: body(16),
      bodySmall: body(14, FontWeight.w400, look.muted),
      labelLarge: label,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: AppColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.card),
      ),
    ),
    datePickerTheme: DatePickerThemeData(backgroundColor: AppColors.surface),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: look.night,
      contentTextStyle: body(16, FontWeight.w400, Colors.white),
      shape: buttonShape,
    ),
    dividerTheme: DividerThemeData(color: look.border, space: 1, thickness: 1),
    cardTheme: CardThemeData(
      color: AppColors.surface,
      elevation: 0,
      margin: const EdgeInsets.only(bottom: AppSpacing.s4),
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        side: BorderSide(color: look.border),
        borderRadius: const BorderRadius.all(Radius.circular(AppRadius.card)),
      ),
    ),
    listTileTheme: ListTileThemeData(
      iconColor: look.link,
      titleTextStyle: label,
      subtitleTextStyle: body(14, FontWeight.w400, look.muted),
    ),
    checkboxTheme: CheckboxThemeData(
      side: BorderSide(color: look.borderStrong, width: 2),
      shape: RoundedRectangleBorder(
        borderRadius: const BorderRadius.all(Radius.circular(AppSpacing.s1)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surface,
      prefixIconColor: look.muted,
      suffixIconColor: look.muted,
      labelStyle: body(16, FontWeight.w400, look.muted),
      helperStyle: body(14, FontWeight.w400, look.muted),
      errorStyle: body(14, FontWeight.w400, AppColors.danger),
      border: fieldBorder(look.borderStrong),
      enabledBorder: fieldBorder(look.borderStrong),
      focusedBorder: fieldBorder(look.primary, 2),
      errorBorder: fieldBorder(AppColors.danger),
      focusedErrorBorder: fieldBorder(AppColors.danger, 2),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        padding: buttonPadding,
        minimumSize: buttonSize,
        shape: buttonShape,
        textStyle: label,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        backgroundColor: AppColors.surface,
        padding: buttonPadding,
        minimumSize: buttonSize,
        shape: buttonShape,
        side: BorderSide(color: look.primary),
        textStyle: label,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: look.link,
        textStyle: label,
        shape: buttonShape,
      ),
    ),
  );
}
