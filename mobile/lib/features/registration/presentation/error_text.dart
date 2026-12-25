import 'dart:async';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../../../core/api/api_client.dart';
import '../../../l10n/app_localizations.dart';

/// Translates backend error codes (registration, accounts, los, market, agreements, money, loans, payment_accounts and notify).
String errorText(AppLocalizations l10n, Object error) {
  if (error is SocketException ||
      error is http.ClientException ||
      error is TimeoutException) {
    return l10n.errorNetwork;
  }
  if (error is! ApiException) return l10n.errorGeneric;
  return codeText(l10n, error.code) ??
      (error.statusCode == 400 ? l10n.errorInput : l10n.errorGeneric);
}

/// Null for a code this version of the app does not know.
String? codeText(AppLocalizations l10n, String? code) => switch (code) {
  'invalid_phone' => l10n.errorPhone,
  'otp_too_soon' => l10n.errorOtpTooSoon,
  'otp_invalid' => l10n.errorOtpInvalid,
  'otp_expired' => l10n.errorOtpExpired,
  'otp_locked' => l10n.errorOtpLocked,
  'under_age' => l10n.errorUnderAge,
  'invalid_pan' => l10n.errorPan,
  'tax_exceeds_income' => l10n.errorTax,
  'image_too_large' => l10n.errorImageSize,
  'image_type' => l10n.errorImageType,
  'file_too_large' => l10n.errorFileSize,
  'file_type' => l10n.errorFileType,
  'too_many_files' => l10n.errorTooManyFiles,
  'face_not_verified' => l10n.errorFace,
  'login_failed' => l10n.errorLogin,
  'login_locked' => l10n.errorLoginLocked,
  'password_weak' => l10n.errorPasswordWeak,
  'password_wrong' => l10n.errorPasswordWrong,
  'not_approved' => l10n.errorNotApproved,
  'staff_not_allowed' => l10n.errorStaff,
  'nid_mismatch' => l10n.errorNidMismatch,
  'nid_not_found' => l10n.errorNidNotFound,
  'nid_used' => l10n.errorNidUsed,
  'consent_required' => l10n.errorConsent,
  'provider_unavailable' ||
  'mifos_unavailable' ||
  'mifos_refused' => l10n.errorUnavailable,
  'amount_too_low' => l10n.errorAmountLow,
  'amount_too_high' => l10n.errorAmountHigh,
  'term_not_allowed' => l10n.errorTerm,
  'too_many_requests' => l10n.errorTooManyRequests,
  'role_missing' => l10n.errorRole,
  'move_not_allowed' || 'cannot_cancel' => l10n.errorRequestMoved,
  'not_found' => l10n.errorNotFound,
  'purpose_number' => l10n.errorPurposeNumber,
  'lend_request_needed' => l10n.errorLendRequestNeeded,
  'does_not_fit' => l10n.errorDoesNotFit,
  'already_pledged' => l10n.errorAlreadyPledged,
  'listing_full' => l10n.errorListingFull,
  'listing_closed' => l10n.errorListingClosed,
  'own_listing' => l10n.errorOwnListing,
  'borrower_cap' => l10n.errorBorrowerCap,
  'lend_request_left' => l10n.errorLendRequestLeft,
  'amount_left' => l10n.errorAmountLeft,
  'small_rest' => l10n.errorSmallRest,
  'risk_not_accepted' => l10n.pledgeAccept,
  'agreement_not_ready' => l10n.errorAgreementNotReady,
  'agreement_changed' => l10n.errorAgreementChanged,
  'agreement_not_read' => l10n.openItFirst,
  'signing_closed' => l10n.errorSigningClosed,
  'rate_not_allowed' => l10n.errorRateNotAllowed,
  'payment_not_due' => l10n.errorPaymentNotDue,
  'amount_changed' => l10n.errorAmountChanged,
  'payoff_not_yet' => l10n.errorPayoffNotYet,
  'books_not_ready' => l10n.errorBooksNotReady,
  'already_signed' => l10n.errorAlreadySigned,
  'payment_account_needed' => l10n.errorAccountNeeded,
  'account_not_yours' => l10n.errorAccountNotYours,
  'account_in_use' => l10n.errorAccountInUse,
  'cannot_cancel_pledge' => l10n.errorCannotCancelPledge,
  _ => null,
};
