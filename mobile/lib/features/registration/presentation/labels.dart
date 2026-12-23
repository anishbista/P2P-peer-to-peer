import 'package:flutter/material.dart';

import '../../../l10n/app_localizations.dart';
import '../domain/registration.dart';

/// Translated labels for API values.
String stepLabel(AppLocalizations l10n, RegistrationStep step) =>
    switch (step) {
      RegistrationStep.personal => l10n.stepPersonal,
      RegistrationStep.nidUpload => l10n.stepNidUpload,
      RegistrationStep.nidConfirm => l10n.stepNidConfirm,
      RegistrationStep.face => l10n.stepFace,
      RegistrationStep.income => l10n.stepIncome,
      RegistrationStep.tds => l10n.stepTds,
      RegistrationStep.review || RegistrationStep.done => l10n.stepReview,
      RegistrationStep.biometric => l10n.stepBiometric,
    };

IconData stepIcon(RegistrationStep step) => switch (step) {
  RegistrationStep.personal => Icons.person_outline,
  RegistrationStep.nidUpload => Icons.badge_outlined,
  RegistrationStep.nidConfirm => Icons.fact_check_outlined,
  RegistrationStep.face => Icons.face_outlined,
  RegistrationStep.income => Icons.work_outline,
  RegistrationStep.tds => Icons.receipt_long_outlined,
  RegistrationStep.review || RegistrationStep.done => Icons.checklist,
  RegistrationStep.biometric => Icons.fingerprint,
};

Map<String, String> genderOptions(AppLocalizations l10n) => {
  'male': l10n.genderMale,
  'female': l10n.genderFemale,
  'other': l10n.genderOther,
};

Map<String, String> provinceOptions(AppLocalizations l10n) => {
  'koshi': l10n.provinceKoshi,
  'madhesh': l10n.provinceMadhesh,
  'bagmati': l10n.provinceBagmati,
  'gandaki': l10n.provinceGandaki,
  'lumbini': l10n.provinceLumbini,
  'karnali': l10n.provinceKarnali,
  'sudurpashchim': l10n.provinceSudurpashchim,
};

Map<String, String> incomeSourceOptions(AppLocalizations l10n) => {
  IncomeDetails.salary: l10n.sourceSalary,
  'business': l10n.sourceBusiness,
  'self_employed': l10n.sourceSelfEmployed,
  'agriculture': l10n.sourceAgriculture,
  'remittance': l10n.sourceRemittance,
  'other': l10n.sourceOther,
};

Map<String, String> employmentTypeOptions(AppLocalizations l10n) => {
  'permanent': l10n.employmentPermanent,
  'contract': l10n.employmentContract,
  'part_time': l10n.employmentPartTime,
};
