import 'package:flutter/material.dart';

import 'tokens.dart';

ThemeData buildAppTheme() {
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
    fontFamily: AppFonts.heading,
    fontSize: size,
    fontWeight: FontWeight.w700,
    height: 1.4,
    color: AppColors.text,
  );
  TextStyle body(
    double size, [
    FontWeight weight = FontWeight.w400,
    Color color = AppColors.text,
  ]) => TextStyle(
    fontFamily: AppFonts.body,
    fontSize: size,
    fontWeight: weight,
    height: 1.5,
    letterSpacing: 0,
    color: color,
  );
  final label = body(16, FontWeight.w600);

  return ThemeData(
    useMaterial3: true,
    fontFamily: AppFonts.body,
    scaffoldBackgroundColor: AppColors.background,
    colorScheme: ColorScheme.fromSeed(
      seedColor: AppColors.primary,
      primary: AppColors.primary,
      primaryContainer: AppColors.primarySoft,
      surface: AppColors.surface,
      onSurface: AppColors.text,
      onSurfaceVariant: AppColors.muted,
      outline: AppColors.borderStrong,
      outlineVariant: AppColors.border,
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
      bodySmall: body(14, FontWeight.w400, AppColors.muted),
      labelLarge: label,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: AppColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.card),
      ),
    ),
    datePickerTheme: const DatePickerThemeData(
      backgroundColor: AppColors.surface,
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: AppColors.night,
      contentTextStyle: body(16, FontWeight.w400, Colors.white),
      shape: buttonShape,
    ),
    dividerTheme: const DividerThemeData(
      color: AppColors.border,
      space: 1,
      thickness: 1,
    ),
    cardTheme: const CardThemeData(
      color: AppColors.surface,
      elevation: 0,
      margin: EdgeInsets.only(bottom: AppSpacing.s4),
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        side: BorderSide(color: AppColors.border),
        borderRadius: BorderRadius.all(Radius.circular(AppRadius.card)),
      ),
    ),
    listTileTheme: ListTileThemeData(
      iconColor: AppColors.primary,
      titleTextStyle: label,
      subtitleTextStyle: body(14, FontWeight.w400, AppColors.muted),
    ),
    checkboxTheme: const CheckboxThemeData(
      side: BorderSide(color: AppColors.borderStrong, width: 2),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(AppSpacing.s1)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surface,
      prefixIconColor: AppColors.muted,
      suffixIconColor: AppColors.muted,
      labelStyle: body(16, FontWeight.w400, AppColors.muted),
      helperStyle: body(14, FontWeight.w400, AppColors.muted),
      errorStyle: body(14, FontWeight.w400, AppColors.danger),
      border: fieldBorder(AppColors.borderStrong),
      enabledBorder: fieldBorder(AppColors.borderStrong),
      focusedBorder: fieldBorder(AppColors.primary, 2),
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
        side: const BorderSide(color: AppColors.primary),
        textStyle: label,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(textStyle: label, shape: buttonShape),
    ),
  );
}
