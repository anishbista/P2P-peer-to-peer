import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_ne.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ne'),
  ];

  /// No description provided for @continueButton.
  ///
  /// In en, this message translates to:
  /// **'Continue'**
  String get continueButton;

  /// No description provided for @saveButton.
  ///
  /// In en, this message translates to:
  /// **'Confirm and save'**
  String get saveButton;

  /// No description provided for @skipButton.
  ///
  /// In en, this message translates to:
  /// **'Skip for now'**
  String get skipButton;

  /// No description provided for @retryButton.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get retryButton;

  /// No description provided for @editButton.
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get editButton;

  /// No description provided for @closeButton.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get closeButton;

  /// No description provided for @changeLanguage.
  ///
  /// In en, this message translates to:
  /// **'Change language'**
  String get changeLanguage;

  /// No description provided for @optional.
  ///
  /// In en, this message translates to:
  /// **'optional'**
  String get optional;

  /// No description provided for @phoneTitle.
  ///
  /// In en, this message translates to:
  /// **'Enter your mobile number'**
  String get phoneTitle;

  /// No description provided for @phoneLabel.
  ///
  /// In en, this message translates to:
  /// **'Mobile number'**
  String get phoneLabel;

  /// No description provided for @termsAgree.
  ///
  /// In en, this message translates to:
  /// **'I agree to the terms and conditions'**
  String get termsAgree;

  /// No description provided for @termsRead.
  ///
  /// In en, this message translates to:
  /// **'Read the terms and conditions'**
  String get termsRead;

  /// No description provided for @termsTitle.
  ///
  /// In en, this message translates to:
  /// **'Terms and conditions'**
  String get termsTitle;

  /// No description provided for @termsBody.
  ///
  /// In en, this message translates to:
  /// **'Draft: the final terms and conditions will appear here.'**
  String get termsBody;

  /// No description provided for @otpTitle.
  ///
  /// In en, this message translates to:
  /// **'Enter the code'**
  String get otpTitle;

  /// No description provided for @otpLabel.
  ///
  /// In en, this message translates to:
  /// **'6-digit code'**
  String get otpLabel;

  /// No description provided for @otpResend.
  ///
  /// In en, this message translates to:
  /// **'Send a new code'**
  String get otpResend;

  /// No description provided for @stepPersonal.
  ///
  /// In en, this message translates to:
  /// **'Personal details'**
  String get stepPersonal;

  /// No description provided for @stepNidUpload.
  ///
  /// In en, this message translates to:
  /// **'National ID card'**
  String get stepNidUpload;

  /// No description provided for @stepNidConfirm.
  ///
  /// In en, this message translates to:
  /// **'Confirm National ID details'**
  String get stepNidConfirm;

  /// No description provided for @stepFace.
  ///
  /// In en, this message translates to:
  /// **'Face scan'**
  String get stepFace;

  /// No description provided for @stepIncome.
  ///
  /// In en, this message translates to:
  /// **'Work and income'**
  String get stepIncome;

  /// No description provided for @stepTds.
  ///
  /// In en, this message translates to:
  /// **'Last year\'s TDS'**
  String get stepTds;

  /// No description provided for @stepReview.
  ///
  /// In en, this message translates to:
  /// **'Review and submit'**
  String get stepReview;

  /// No description provided for @stepBiometric.
  ///
  /// In en, this message translates to:
  /// **'Fingerprint unlock'**
  String get stepBiometric;

  /// No description provided for @firstName.
  ///
  /// In en, this message translates to:
  /// **'First name'**
  String get firstName;

  /// No description provided for @middleName.
  ///
  /// In en, this message translates to:
  /// **'Middle name'**
  String get middleName;

  /// No description provided for @lastName.
  ///
  /// In en, this message translates to:
  /// **'Last name'**
  String get lastName;

  /// No description provided for @dateOfBirth.
  ///
  /// In en, this message translates to:
  /// **'Date of birth (AD)'**
  String get dateOfBirth;

  /// No description provided for @gender.
  ///
  /// In en, this message translates to:
  /// **'Gender'**
  String get gender;

  /// No description provided for @genderMale.
  ///
  /// In en, this message translates to:
  /// **'Male'**
  String get genderMale;

  /// No description provided for @genderFemale.
  ///
  /// In en, this message translates to:
  /// **'Female'**
  String get genderFemale;

  /// No description provided for @genderOther.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get genderOther;

  /// No description provided for @email.
  ///
  /// In en, this message translates to:
  /// **'Email'**
  String get email;

  /// No description provided for @province.
  ///
  /// In en, this message translates to:
  /// **'Province'**
  String get province;

  /// No description provided for @provinceKoshi.
  ///
  /// In en, this message translates to:
  /// **'Koshi'**
  String get provinceKoshi;

  /// No description provided for @provinceMadhesh.
  ///
  /// In en, this message translates to:
  /// **'Madhesh'**
  String get provinceMadhesh;

  /// No description provided for @provinceBagmati.
  ///
  /// In en, this message translates to:
  /// **'Bagmati'**
  String get provinceBagmati;

  /// No description provided for @provinceGandaki.
  ///
  /// In en, this message translates to:
  /// **'Gandaki'**
  String get provinceGandaki;

  /// No description provided for @provinceLumbini.
  ///
  /// In en, this message translates to:
  /// **'Lumbini'**
  String get provinceLumbini;

  /// No description provided for @provinceKarnali.
  ///
  /// In en, this message translates to:
  /// **'Karnali'**
  String get provinceKarnali;

  /// No description provided for @provinceSudurpashchim.
  ///
  /// In en, this message translates to:
  /// **'Sudurpashchim'**
  String get provinceSudurpashchim;

  /// No description provided for @district.
  ///
  /// In en, this message translates to:
  /// **'District'**
  String get district;

  /// No description provided for @municipality.
  ///
  /// In en, this message translates to:
  /// **'Municipality'**
  String get municipality;

  /// No description provided for @ward.
  ///
  /// In en, this message translates to:
  /// **'Ward number'**
  String get ward;

  /// No description provided for @nidUploadHelp.
  ///
  /// In en, this message translates to:
  /// **'Add a clear photo of the front of your card. We will read the details for you.'**
  String get nidUploadHelp;

  /// No description provided for @nidFront.
  ///
  /// In en, this message translates to:
  /// **'Front of card'**
  String get nidFront;

  /// No description provided for @takePhoto.
  ///
  /// In en, this message translates to:
  /// **'Camera'**
  String get takePhoto;

  /// No description provided for @chooseFromGallery.
  ///
  /// In en, this message translates to:
  /// **'Gallery'**
  String get chooseFromGallery;

  /// No description provided for @uploadAgain.
  ///
  /// In en, this message translates to:
  /// **'Upload a different photo'**
  String get uploadAgain;

  /// No description provided for @checkExtracted.
  ///
  /// In en, this message translates to:
  /// **'We filled this in from your photo. Check it and correct any mistakes.'**
  String get checkExtracted;

  /// No description provided for @nidConsent.
  ///
  /// In en, this message translates to:
  /// **'I agree that these details are compared with the National ID register, to confirm who I am'**
  String get nidConsent;

  /// No description provided for @nidNumber.
  ///
  /// In en, this message translates to:
  /// **'National ID number'**
  String get nidNumber;

  /// No description provided for @fullName.
  ///
  /// In en, this message translates to:
  /// **'Full name (English)'**
  String get fullName;

  /// No description provided for @fullNameNe.
  ///
  /// In en, this message translates to:
  /// **'Full name (Nepali)'**
  String get fullNameNe;

  /// No description provided for @citizenshipNumber.
  ///
  /// In en, this message translates to:
  /// **'Citizenship number'**
  String get citizenshipNumber;

  /// No description provided for @permanentAddress.
  ///
  /// In en, this message translates to:
  /// **'Permanent address'**
  String get permanentAddress;

  /// No description provided for @fatherName.
  ///
  /// In en, this message translates to:
  /// **'Father\'s name'**
  String get fatherName;

  /// No description provided for @motherName.
  ///
  /// In en, this message translates to:
  /// **'Mother\'s name'**
  String get motherName;

  /// No description provided for @faceHelp.
  ///
  /// In en, this message translates to:
  /// **'Hold the phone at eye level in good light, then follow the instructions.'**
  String get faceHelp;

  /// No description provided for @faceStart.
  ///
  /// In en, this message translates to:
  /// **'Start scan'**
  String get faceStart;

  /// No description provided for @faceLook.
  ///
  /// In en, this message translates to:
  /// **'Look straight at the camera'**
  String get faceLook;

  /// No description provided for @faceBlink.
  ///
  /// In en, this message translates to:
  /// **'Blink your eyes'**
  String get faceBlink;

  /// No description provided for @faceTurn.
  ///
  /// In en, this message translates to:
  /// **'Turn your head slowly to each side'**
  String get faceTurn;

  /// No description provided for @faceChecking.
  ///
  /// In en, this message translates to:
  /// **'Checking…'**
  String get faceChecking;

  /// No description provided for @faceCameraError.
  ///
  /// In en, this message translates to:
  /// **'The camera could not be opened. Allow camera access in your phone\'s settings and try again.'**
  String get faceCameraError;

  /// No description provided for @incomeSource.
  ///
  /// In en, this message translates to:
  /// **'How do you earn money?'**
  String get incomeSource;

  /// No description provided for @sourceSalary.
  ///
  /// In en, this message translates to:
  /// **'Salary'**
  String get sourceSalary;

  /// No description provided for @sourceBusiness.
  ///
  /// In en, this message translates to:
  /// **'Business'**
  String get sourceBusiness;

  /// No description provided for @sourceSelfEmployed.
  ///
  /// In en, this message translates to:
  /// **'Self-employed'**
  String get sourceSelfEmployed;

  /// No description provided for @sourceAgriculture.
  ///
  /// In en, this message translates to:
  /// **'Agriculture'**
  String get sourceAgriculture;

  /// No description provided for @sourceRemittance.
  ///
  /// In en, this message translates to:
  /// **'Remittance'**
  String get sourceRemittance;

  /// No description provided for @sourceOther.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get sourceOther;

  /// No description provided for @organization.
  ///
  /// In en, this message translates to:
  /// **'Organization or business name'**
  String get organization;

  /// No description provided for @designation.
  ///
  /// In en, this message translates to:
  /// **'Designation'**
  String get designation;

  /// No description provided for @employmentType.
  ///
  /// In en, this message translates to:
  /// **'Job type'**
  String get employmentType;

  /// No description provided for @employmentPermanent.
  ///
  /// In en, this message translates to:
  /// **'Permanent'**
  String get employmentPermanent;

  /// No description provided for @employmentContract.
  ///
  /// In en, this message translates to:
  /// **'Contract'**
  String get employmentContract;

  /// No description provided for @employmentPartTime.
  ///
  /// In en, this message translates to:
  /// **'Part-time'**
  String get employmentPartTime;

  /// No description provided for @yearsOfService.
  ///
  /// In en, this message translates to:
  /// **'Years of service'**
  String get yearsOfService;

  /// No description provided for @monthlyIncome.
  ///
  /// In en, this message translates to:
  /// **'Monthly income (NPR)'**
  String get monthlyIncome;

  /// No description provided for @otherIncome.
  ///
  /// In en, this message translates to:
  /// **'Other monthly income (NPR)'**
  String get otherIncome;

  /// No description provided for @pan.
  ///
  /// In en, this message translates to:
  /// **'PAN number'**
  String get pan;

  /// No description provided for @tdsHelp.
  ///
  /// In en, this message translates to:
  /// **'Add a photo of last year\'s TDS certificate. You can skip this step.'**
  String get tdsHelp;

  /// No description provided for @tdsCertificate.
  ///
  /// In en, this message translates to:
  /// **'TDS certificate'**
  String get tdsCertificate;

  /// No description provided for @fiscalYear.
  ///
  /// In en, this message translates to:
  /// **'Fiscal year (BS), e.g. 2082/83'**
  String get fiscalYear;

  /// No description provided for @employer.
  ///
  /// In en, this message translates to:
  /// **'Employer'**
  String get employer;

  /// No description provided for @grossIncome.
  ///
  /// In en, this message translates to:
  /// **'Gross income (NPR)'**
  String get grossIncome;

  /// No description provided for @taxDeducted.
  ///
  /// In en, this message translates to:
  /// **'Tax deducted (NPR)'**
  String get taxDeducted;

  /// No description provided for @reviewHelp.
  ///
  /// In en, this message translates to:
  /// **'Check each step before you submit. You cannot edit after submitting.'**
  String get reviewHelp;

  /// No description provided for @skipped.
  ///
  /// In en, this message translates to:
  /// **'Skipped'**
  String get skipped;

  /// No description provided for @declaration.
  ///
  /// In en, this message translates to:
  /// **'I confirm that these details are true and correct'**
  String get declaration;

  /// No description provided for @submitButton.
  ///
  /// In en, this message translates to:
  /// **'Submit'**
  String get submitButton;

  /// No description provided for @biometricHelp.
  ///
  /// In en, this message translates to:
  /// **'Unlock the app with your fingerprint. It never leaves your phone.'**
  String get biometricHelp;

  /// No description provided for @biometricEnable.
  ///
  /// In en, this message translates to:
  /// **'Turn on fingerprint'**
  String get biometricEnable;

  /// No description provided for @biometricUnavailable.
  ///
  /// In en, this message translates to:
  /// **'No fingerprint is set up on this phone. Add one in your phone\'s settings, or skip this step.'**
  String get biometricUnavailable;

  /// No description provided for @biometricReason.
  ///
  /// In en, this message translates to:
  /// **'Scan your fingerprint to continue'**
  String get biometricReason;

  /// No description provided for @biometricFailed.
  ///
  /// In en, this message translates to:
  /// **'Your fingerprint was not recognized.'**
  String get biometricFailed;

  /// No description provided for @unlockTitle.
  ///
  /// In en, this message translates to:
  /// **'App locked'**
  String get unlockTitle;

  /// No description provided for @unlockButton.
  ///
  /// In en, this message translates to:
  /// **'Unlock'**
  String get unlockButton;

  /// No description provided for @usePhoneInstead.
  ///
  /// In en, this message translates to:
  /// **'Sign in with mobile number'**
  String get usePhoneInstead;

  /// No description provided for @statusSubmittedTitle.
  ///
  /// In en, this message translates to:
  /// **'Application submitted'**
  String get statusSubmittedTitle;

  /// No description provided for @statusSubmittedBody.
  ///
  /// In en, this message translates to:
  /// **'We are reviewing your details.'**
  String get statusSubmittedBody;

  /// No description provided for @statusRejectedTitle.
  ///
  /// In en, this message translates to:
  /// **'Application not approved'**
  String get statusRejectedTitle;

  /// No description provided for @signOut.
  ///
  /// In en, this message translates to:
  /// **'Sign out'**
  String get signOut;

  /// No description provided for @fieldRequired.
  ///
  /// In en, this message translates to:
  /// **'This field is required.'**
  String get fieldRequired;

  /// No description provided for @fieldInvalid.
  ///
  /// In en, this message translates to:
  /// **'Check this value.'**
  String get fieldInvalid;

  /// No description provided for @errorGeneric.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Try again.'**
  String get errorGeneric;

  /// No description provided for @errorInput.
  ///
  /// In en, this message translates to:
  /// **'Some details are not valid. Check them and try again.'**
  String get errorInput;

  /// No description provided for @errorNetwork.
  ///
  /// In en, this message translates to:
  /// **'Could not connect. Check your internet and try again.'**
  String get errorNetwork;

  /// No description provided for @errorPhone.
  ///
  /// In en, this message translates to:
  /// **'Enter a 10-digit number starting with 97 or 98.'**
  String get errorPhone;

  /// No description provided for @errorOtpTooSoon.
  ///
  /// In en, this message translates to:
  /// **'Wait a minute before requesting another code.'**
  String get errorOtpTooSoon;

  /// No description provided for @errorOtpInvalid.
  ///
  /// In en, this message translates to:
  /// **'The code is not correct.'**
  String get errorOtpInvalid;

  /// No description provided for @errorOtpExpired.
  ///
  /// In en, this message translates to:
  /// **'This code has expired. Request a new one.'**
  String get errorOtpExpired;

  /// No description provided for @errorOtpLocked.
  ///
  /// In en, this message translates to:
  /// **'Too many wrong attempts. Request a new code.'**
  String get errorOtpLocked;

  /// No description provided for @errorUnderAge.
  ///
  /// In en, this message translates to:
  /// **'You must be at least 18 years old.'**
  String get errorUnderAge;

  /// No description provided for @errorPan.
  ///
  /// In en, this message translates to:
  /// **'PAN must be 9 digits.'**
  String get errorPan;

  /// No description provided for @errorTax.
  ///
  /// In en, this message translates to:
  /// **'Tax deducted cannot exceed gross income.'**
  String get errorTax;

  /// No description provided for @errorImageSize.
  ///
  /// In en, this message translates to:
  /// **'The photo must be 5 MB or smaller.'**
  String get errorImageSize;

  /// No description provided for @errorImageType.
  ///
  /// In en, this message translates to:
  /// **'Use a JPEG or PNG photo.'**
  String get errorImageType;

  /// No description provided for @errorPhotoAccess.
  ///
  /// In en, this message translates to:
  /// **'Could not open the camera or gallery. Check the app\'s permissions, or try the other option.'**
  String get errorPhotoAccess;

  /// No description provided for @errorFace.
  ///
  /// In en, this message translates to:
  /// **'We could not verify your face. Try again.'**
  String get errorFace;

  /// No description provided for @errorUnavailable.
  ///
  /// In en, this message translates to:
  /// **'This service does not answer right now. Try again later.'**
  String get errorUnavailable;

  /// No description provided for @errorNidMismatch.
  ///
  /// In en, this message translates to:
  /// **'The name or birth date does not match the National ID register. Correct them to be the same as on your card.'**
  String get errorNidMismatch;

  /// No description provided for @errorNidNotFound.
  ///
  /// In en, this message translates to:
  /// **'This National ID number is not in the register. Check the number on your card.'**
  String get errorNidNotFound;

  /// No description provided for @errorNidUsed.
  ///
  /// In en, this message translates to:
  /// **'Another account already uses this National ID. If it is yours, sign in with the mobile number you used before.'**
  String get errorNidUsed;

  /// No description provided for @errorConsent.
  ///
  /// In en, this message translates to:
  /// **'Agree to the National ID check to continue.'**
  String get errorConsent;

  /// No description provided for @backButton.
  ///
  /// In en, this message translates to:
  /// **'Back'**
  String get backButton;

  /// No description provided for @nidPhotoSaved.
  ///
  /// In en, this message translates to:
  /// **'Your card photo is already saved. Add another only if you want to replace it.'**
  String get nidPhotoSaved;

  /// No description provided for @faceAlreadyVerified.
  ///
  /// In en, this message translates to:
  /// **'Your face is already verified.'**
  String get faceAlreadyVerified;

  /// No description provided for @faceKeep.
  ///
  /// In en, this message translates to:
  /// **'Continue without a new scan'**
  String get faceKeep;

  /// No description provided for @photoHint.
  ///
  /// In en, this message translates to:
  /// **'Place the whole card in the frame and avoid glare.'**
  String get photoHint;

  /// No description provided for @photoAdded.
  ///
  /// In en, this message translates to:
  /// **'Photo added'**
  String get photoAdded;

  /// No description provided for @leaveTitle.
  ///
  /// In en, this message translates to:
  /// **'Use a different mobile number?'**
  String get leaveTitle;

  /// No description provided for @leaveBody.
  ///
  /// In en, this message translates to:
  /// **'You will be signed out. Your saved details are kept for this number.'**
  String get leaveBody;

  /// No description provided for @leaveConfirm.
  ///
  /// In en, this message translates to:
  /// **'Sign out'**
  String get leaveConfirm;

  /// No description provided for @leaveCancel.
  ///
  /// In en, this message translates to:
  /// **'Stay'**
  String get leaveCancel;

  /// No description provided for @sectionName.
  ///
  /// In en, this message translates to:
  /// **'About you'**
  String get sectionName;

  /// No description provided for @sectionAddress.
  ///
  /// In en, this message translates to:
  /// **'Contact and address'**
  String get sectionAddress;

  /// No description provided for @sectionCard.
  ///
  /// In en, this message translates to:
  /// **'Card details'**
  String get sectionCard;

  /// No description provided for @sectionFamily.
  ///
  /// In en, this message translates to:
  /// **'Address and family'**
  String get sectionFamily;

  /// No description provided for @sectionWork.
  ///
  /// In en, this message translates to:
  /// **'Work'**
  String get sectionWork;

  /// No description provided for @sectionIncome.
  ///
  /// In en, this message translates to:
  /// **'Income'**
  String get sectionIncome;

  /// No description provided for @stepProgress.
  ///
  /// In en, this message translates to:
  /// **'Step {current} of {total}'**
  String stepProgress(int current, int total);

  /// No description provided for @otpHelp.
  ///
  /// In en, this message translates to:
  /// **'Enter the code sent to {phone}.'**
  String otpHelp(String phone);

  /// No description provided for @otpResendIn.
  ///
  /// In en, this message translates to:
  /// **'Send a new code in {seconds}s'**
  String otpResendIn(int seconds);

  /// No description provided for @loginTitle.
  ///
  /// In en, this message translates to:
  /// **'Log in'**
  String get loginTitle;

  /// No description provided for @loginHelp.
  ///
  /// In en, this message translates to:
  /// **'For approved accounts. Use your mobile number and password.'**
  String get loginHelp;

  /// No description provided for @loginSavedHelp.
  ///
  /// In en, this message translates to:
  /// **'Welcome back. Log in to {phone}.'**
  String loginSavedHelp(String phone);

  /// No description provided for @loginButton.
  ///
  /// In en, this message translates to:
  /// **'Log in'**
  String get loginButton;

  /// No description provided for @loginLink.
  ///
  /// In en, this message translates to:
  /// **'Already approved? Log in with password'**
  String get loginLink;

  /// No description provided for @registerLink.
  ///
  /// In en, this message translates to:
  /// **'New here, or waiting for approval? Use an SMS code'**
  String get registerLink;

  /// No description provided for @loginFingerprint.
  ///
  /// In en, this message translates to:
  /// **'Log in with fingerprint'**
  String get loginFingerprint;

  /// No description provided for @useAnotherNumber.
  ///
  /// In en, this message translates to:
  /// **'Use another number'**
  String get useAnotherNumber;

  /// No description provided for @password.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get password;

  /// No description provided for @newPassword.
  ///
  /// In en, this message translates to:
  /// **'New password'**
  String get newPassword;

  /// No description provided for @currentPassword.
  ///
  /// In en, this message translates to:
  /// **'Current password'**
  String get currentPassword;

  /// No description provided for @confirmPassword.
  ///
  /// In en, this message translates to:
  /// **'Type the new password again'**
  String get confirmPassword;

  /// No description provided for @passwordRule.
  ///
  /// In en, this message translates to:
  /// **'At least 8 characters, with letters. Avoid common passwords.'**
  String get passwordRule;

  /// No description provided for @showPassword.
  ///
  /// In en, this message translates to:
  /// **'Show password'**
  String get showPassword;

  /// No description provided for @hidePassword.
  ///
  /// In en, this message translates to:
  /// **'Hide password'**
  String get hidePassword;

  /// No description provided for @forgotPassword.
  ///
  /// In en, this message translates to:
  /// **'Forgot password?'**
  String get forgotPassword;

  /// No description provided for @forgotTitle.
  ///
  /// In en, this message translates to:
  /// **'Reset your password'**
  String get forgotTitle;

  /// No description provided for @forgotHelp.
  ///
  /// In en, this message translates to:
  /// **'We will send a 6-digit code to your mobile number.'**
  String get forgotHelp;

  /// No description provided for @forgotCodeHelp.
  ///
  /// In en, this message translates to:
  /// **'If {phone} has an approved account, we sent it a code. Enter it with a new password.'**
  String forgotCodeHelp(String phone);

  /// No description provided for @sendCode.
  ///
  /// In en, this message translates to:
  /// **'Send code'**
  String get sendCode;

  /// No description provided for @resetButton.
  ///
  /// In en, this message translates to:
  /// **'Save and log in'**
  String get resetButton;

  /// No description provided for @createPasswordTitle.
  ///
  /// In en, this message translates to:
  /// **'Create a password'**
  String get createPasswordTitle;

  /// No description provided for @createPasswordHelp.
  ///
  /// In en, this message translates to:
  /// **'Your account is approved. Create a password to log in from now on.'**
  String get createPasswordHelp;

  /// No description provided for @changePasswordTitle.
  ///
  /// In en, this message translates to:
  /// **'Change password'**
  String get changePasswordTitle;

  /// No description provided for @passwordSaved.
  ///
  /// In en, this message translates to:
  /// **'Password saved.'**
  String get passwordSaved;

  /// No description provided for @savePassword.
  ///
  /// In en, this message translates to:
  /// **'Save password'**
  String get savePassword;

  /// No description provided for @homeVerified.
  ///
  /// In en, this message translates to:
  /// **'Verified account'**
  String get homeVerified;

  /// No description provided for @homeDetails.
  ///
  /// In en, this message translates to:
  /// **'Your details'**
  String get homeDetails;

  /// No description provided for @homeSecurity.
  ///
  /// In en, this message translates to:
  /// **'Security'**
  String get homeSecurity;

  /// No description provided for @fingerprintLogin.
  ///
  /// In en, this message translates to:
  /// **'Log in with fingerprint'**
  String get fingerprintLogin;

  /// No description provided for @fingerprintLoginHelp.
  ///
  /// In en, this message translates to:
  /// **'Your password always works too.'**
  String get fingerprintLoginHelp;

  /// No description provided for @logOut.
  ///
  /// In en, this message translates to:
  /// **'Log out'**
  String get logOut;

  /// No description provided for @checkStatus.
  ///
  /// In en, this message translates to:
  /// **'Check again'**
  String get checkStatus;

  /// No description provided for @rejectionReason.
  ///
  /// In en, this message translates to:
  /// **'Reason: {reason}'**
  String rejectionReason(String reason);

  /// No description provided for @fixDetails.
  ///
  /// In en, this message translates to:
  /// **'Correct my details'**
  String get fixDetails;

  /// No description provided for @errorLogin.
  ///
  /// In en, this message translates to:
  /// **'The mobile number or password is not correct.'**
  String get errorLogin;

  /// No description provided for @errorLoginLocked.
  ///
  /// In en, this message translates to:
  /// **'Too many wrong attempts. Try again in 15 minutes.'**
  String get errorLoginLocked;

  /// No description provided for @errorPasswordWeak.
  ///
  /// In en, this message translates to:
  /// **'This password is too easy to guess. Use at least 8 characters, with letters.'**
  String get errorPasswordWeak;

  /// No description provided for @errorPasswordWrong.
  ///
  /// In en, this message translates to:
  /// **'Your current password is not correct.'**
  String get errorPasswordWrong;

  /// No description provided for @errorPasswordMatch.
  ///
  /// In en, this message translates to:
  /// **'The passwords do not match.'**
  String get errorPasswordMatch;

  /// No description provided for @errorNotApproved.
  ///
  /// In en, this message translates to:
  /// **'Your application has not been approved yet.'**
  String get errorNotApproved;

  /// No description provided for @fingerprintMissing.
  ///
  /// In en, this message translates to:
  /// **'No fingerprint is set up on this phone. Add one in your phone\'s settings first.'**
  String get fingerprintMissing;

  /// No description provided for @readyTitle.
  ///
  /// In en, this message translates to:
  /// **'Keep these ready'**
  String get readyTitle;

  /// No description provided for @photoPrivacy.
  ///
  /// In en, this message translates to:
  /// **'Only our review team can see your photos.'**
  String get photoPrivacy;

  /// No description provided for @timelineSent.
  ///
  /// In en, this message translates to:
  /// **'Details sent'**
  String get timelineSent;

  /// No description provided for @timelineReview.
  ///
  /// In en, this message translates to:
  /// **'Our team checks your details'**
  String get timelineReview;

  /// No description provided for @timelineOpen.
  ///
  /// In en, this message translates to:
  /// **'Create a password and log in'**
  String get timelineOpen;

  /// No description provided for @errorTitle.
  ///
  /// In en, this message translates to:
  /// **'We could not load your account'**
  String get errorTitle;

  /// No description provided for @errorStaff.
  ///
  /// In en, this message translates to:
  /// **'Staff accounts cannot use the app. Use the web portal.'**
  String get errorStaff;

  /// No description provided for @demoLabel.
  ///
  /// In en, this message translates to:
  /// **'Demo'**
  String get demoLabel;

  /// No description provided for @scenarioCapLifted.
  ///
  /// In en, this message translates to:
  /// **'Scenario: cap lifted (not legal today)'**
  String get scenarioCapLifted;

  /// No description provided for @borrowTitle.
  ///
  /// In en, this message translates to:
  /// **'Borrow'**
  String get borrowTitle;

  /// No description provided for @borrowTileHelp.
  ///
  /// In en, this message translates to:
  /// **'Ask for a loan and see the cost first'**
  String get borrowTileHelp;

  /// No description provided for @lendTitle.
  ///
  /// In en, this message translates to:
  /// **'Lend'**
  String get lendTitle;

  /// No description provided for @lendTileHelp.
  ///
  /// In en, this message translates to:
  /// **'Say how much you want to lend'**
  String get lendTileHelp;

  /// No description provided for @myRequests.
  ///
  /// In en, this message translates to:
  /// **'My requests'**
  String get myRequests;

  /// No description provided for @myRequestsHelp.
  ///
  /// In en, this message translates to:
  /// **'See where each one is'**
  String get myRequestsHelp;

  /// No description provided for @noRequests.
  ///
  /// In en, this message translates to:
  /// **'You have no requests yet.'**
  String get noRequests;

  /// No description provided for @borrowRequestName.
  ///
  /// In en, this message translates to:
  /// **'Borrow request'**
  String get borrowRequestName;

  /// No description provided for @lendRequestName.
  ///
  /// In en, this message translates to:
  /// **'Lend request'**
  String get lendRequestName;

  /// No description provided for @borrowHelp.
  ///
  /// In en, this message translates to:
  /// **'Tell us what you need. You see the cost before you send anything.'**
  String get borrowHelp;

  /// No description provided for @amountLabel.
  ///
  /// In en, this message translates to:
  /// **'Amount (NPR)'**
  String get amountLabel;

  /// No description provided for @amountRange.
  ///
  /// In en, this message translates to:
  /// **'Between {min} and {max}'**
  String amountRange(String min, String max);

  /// No description provided for @monthsLabel.
  ///
  /// In en, this message translates to:
  /// **'Length in months'**
  String get monthsLabel;

  /// No description provided for @purposeLabel.
  ///
  /// In en, this message translates to:
  /// **'What is the loan for?'**
  String get purposeLabel;

  /// No description provided for @purposeHelp.
  ///
  /// In en, this message translates to:
  /// **'Lenders will see this.'**
  String get purposeHelp;

  /// No description provided for @purposeHome.
  ///
  /// In en, this message translates to:
  /// **'Home repair'**
  String get purposeHome;

  /// No description provided for @purposeShop.
  ///
  /// In en, this message translates to:
  /// **'Shop stock'**
  String get purposeShop;

  /// No description provided for @purposeBusiness.
  ///
  /// In en, this message translates to:
  /// **'Business'**
  String get purposeBusiness;

  /// No description provided for @purposeEducation.
  ///
  /// In en, this message translates to:
  /// **'Education'**
  String get purposeEducation;

  /// No description provided for @purposeMedical.
  ///
  /// In en, this message translates to:
  /// **'Medical treatment'**
  String get purposeMedical;

  /// No description provided for @purposeFarming.
  ///
  /// In en, this message translates to:
  /// **'Farming'**
  String get purposeFarming;

  /// No description provided for @purposeVehicle.
  ///
  /// In en, this message translates to:
  /// **'Vehicle'**
  String get purposeVehicle;

  /// No description provided for @purposeHousehold.
  ///
  /// In en, this message translates to:
  /// **'Household goods'**
  String get purposeHousehold;

  /// No description provided for @purposeFamily.
  ///
  /// In en, this message translates to:
  /// **'Family event'**
  String get purposeFamily;

  /// No description provided for @purposeOther.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get purposeOther;

  /// No description provided for @borrowConsent.
  ///
  /// In en, this message translates to:
  /// **'I agree that my credit history, income and bank account are checked for this request.'**
  String get borrowConsent;

  /// No description provided for @seeCost.
  ///
  /// In en, this message translates to:
  /// **'See what it costs'**
  String get seeCost;

  /// No description provided for @noRoomToBorrow.
  ///
  /// In en, this message translates to:
  /// **'You cannot borrow more at the moment.'**
  String get noRoomToBorrow;

  /// No description provided for @seeMyRequests.
  ///
  /// In en, this message translates to:
  /// **'See my requests'**
  String get seeMyRequests;

  /// No description provided for @previewTitle.
  ///
  /// In en, this message translates to:
  /// **'What it costs'**
  String get previewTitle;

  /// No description provided for @previewHelp.
  ///
  /// In en, this message translates to:
  /// **'Nothing has been sent yet.'**
  String get previewHelp;

  /// No description provided for @loanAmount.
  ///
  /// In en, this message translates to:
  /// **'Loan amount'**
  String get loanAmount;

  /// No description provided for @loanLength.
  ///
  /// In en, this message translates to:
  /// **'Length'**
  String get loanLength;

  /// No description provided for @monthsCount.
  ///
  /// In en, this message translates to:
  /// **'{count} months'**
  String monthsCount(int count);

  /// No description provided for @monthlyPayment.
  ///
  /// In en, this message translates to:
  /// **'Monthly payment'**
  String get monthlyPayment;

  /// No description provided for @totalInterest.
  ///
  /// In en, this message translates to:
  /// **'Total interest'**
  String get totalInterest;

  /// No description provided for @yearlyRate.
  ///
  /// In en, this message translates to:
  /// **'Yearly interest'**
  String get yearlyRate;

  /// No description provided for @platformFee.
  ///
  /// In en, this message translates to:
  /// **'Platform fee'**
  String get platformFee;

  /// No description provided for @rateNote.
  ///
  /// In en, this message translates to:
  /// **'This is the highest rate today. After the check, your rate is the same or lower.'**
  String get rateNote;

  /// No description provided for @feeNote.
  ///
  /// In en, this message translates to:
  /// **'The fee is paid separately. It is never taken from the loan.'**
  String get feeNote;

  /// No description provided for @sendRequest.
  ///
  /// In en, this message translates to:
  /// **'Send request'**
  String get sendRequest;

  /// No description provided for @changeRequest.
  ///
  /// In en, this message translates to:
  /// **'Change it'**
  String get changeRequest;

  /// No description provided for @lendHelp.
  ///
  /// In en, this message translates to:
  /// **'Make a plan for how much you want to lend.'**
  String get lendHelp;

  /// No description provided for @lendNoMoney.
  ///
  /// In en, this message translates to:
  /// **'No money moves now. This is only a plan, and you confirm every loan yourself.'**
  String get lendNoMoney;

  /// No description provided for @lendRisk.
  ///
  /// In en, this message translates to:
  /// **'If a borrower does not pay back, you can lose your money.'**
  String get lendRisk;

  /// No description provided for @lendAmountHelp.
  ///
  /// In en, this message translates to:
  /// **'At least {min}. You can offer up to {max}.'**
  String lendAmountHelp(String min, String max);

  /// No description provided for @lowestGrade.
  ///
  /// In en, this message translates to:
  /// **'Lowest grade you accept'**
  String get lowestGrade;

  /// No description provided for @gradeA.
  ///
  /// In en, this message translates to:
  /// **'Only A: very strong'**
  String get gradeA;

  /// No description provided for @gradeB.
  ///
  /// In en, this message translates to:
  /// **'B or better: good'**
  String get gradeB;

  /// No description provided for @gradeC.
  ///
  /// In en, this message translates to:
  /// **'C or better: checked by our team'**
  String get gradeC;

  /// No description provided for @gradeNew.
  ///
  /// In en, this message translates to:
  /// **'Everyone, also without credit history'**
  String get gradeNew;

  /// No description provided for @longestLoan.
  ///
  /// In en, this message translates to:
  /// **'Longest loan you accept, in months'**
  String get longestLoan;

  /// No description provided for @lendConsent.
  ///
  /// In en, this message translates to:
  /// **'I agree that the name on my bank account is checked for this request.'**
  String get lendConsent;

  /// No description provided for @gradeLabel.
  ///
  /// In en, this message translates to:
  /// **'Grade'**
  String get gradeLabel;

  /// No description provided for @askedOn.
  ///
  /// In en, this message translates to:
  /// **'Asked on'**
  String get askedOn;

  /// No description provided for @openUntil.
  ///
  /// In en, this message translates to:
  /// **'Open until'**
  String get openUntil;

  /// No description provided for @reasonsTitle.
  ///
  /// In en, this message translates to:
  /// **'Reasons'**
  String get reasonsTitle;

  /// No description provided for @canBorrowUpTo.
  ///
  /// In en, this message translates to:
  /// **'You can borrow up to {amount}.'**
  String canBorrowUpTo(String amount);

  /// No description provided for @cancelRequest.
  ///
  /// In en, this message translates to:
  /// **'Cancel request'**
  String get cancelRequest;

  /// No description provided for @cancelTitle.
  ///
  /// In en, this message translates to:
  /// **'Cancel this request?'**
  String get cancelTitle;

  /// No description provided for @cancelBody.
  ///
  /// In en, this message translates to:
  /// **'This cannot be undone. You can make a new request later.'**
  String get cancelBody;

  /// No description provided for @keepRequest.
  ///
  /// In en, this message translates to:
  /// **'Keep it'**
  String get keepRequest;

  /// No description provided for @statusUnfinished.
  ///
  /// In en, this message translates to:
  /// **'Not finished'**
  String get statusUnfinished;

  /// No description provided for @statusUnfinishedHelp.
  ///
  /// In en, this message translates to:
  /// **'One of our checks did not answer, so nothing is decided. Try again in a moment.'**
  String get statusUnfinishedHelp;

  /// No description provided for @statusInReview.
  ///
  /// In en, this message translates to:
  /// **'Being checked'**
  String get statusInReview;

  /// No description provided for @statusInReviewTitle.
  ///
  /// In en, this message translates to:
  /// **'Our team is checking your request'**
  String get statusInReviewTitle;

  /// No description provided for @statusInReviewHelp.
  ///
  /// In en, this message translates to:
  /// **'You will see the answer here.'**
  String get statusInReviewHelp;

  /// No description provided for @statusNeedsInfo.
  ///
  /// In en, this message translates to:
  /// **'We have a question'**
  String get statusNeedsInfo;

  /// No description provided for @statusNeedsInfoHelp.
  ///
  /// In en, this message translates to:
  /// **'Our team needs something from you.'**
  String get statusNeedsInfoHelp;

  /// No description provided for @statusListed.
  ///
  /// In en, this message translates to:
  /// **'Approved'**
  String get statusListed;

  /// No description provided for @statusListedHelp.
  ///
  /// In en, this message translates to:
  /// **'Your request is approved. Next, lenders decide if they want to lend to you.'**
  String get statusListedHelp;

  /// No description provided for @statusSigning.
  ///
  /// In en, this message translates to:
  /// **'Ready to sign'**
  String get statusSigning;

  /// No description provided for @statusSigningHelp.
  ///
  /// In en, this message translates to:
  /// **'Lenders have promised the whole amount. Everyone signs the agreement now. No money has moved yet.'**
  String get statusSigningHelp;

  /// No description provided for @statusFunding.
  ///
  /// In en, this message translates to:
  /// **'Collecting the money'**
  String get statusFunding;

  /// No description provided for @statusFundingHelp.
  ///
  /// In en, this message translates to:
  /// **'The lenders are sending their money. You are paid when all of it has arrived.'**
  String get statusFundingHelp;

  /// No description provided for @statusPaidOut.
  ///
  /// In en, this message translates to:
  /// **'Paid out'**
  String get statusPaidOut;

  /// No description provided for @statusPaidOutHelp.
  ///
  /// In en, this message translates to:
  /// **'The money was sent to your bank account.'**
  String get statusPaidOutHelp;

  /// No description provided for @statusDeclined.
  ///
  /// In en, this message translates to:
  /// **'Declined'**
  String get statusDeclined;

  /// No description provided for @statusDeclinedHelp.
  ///
  /// In en, this message translates to:
  /// **'We cannot accept this request. The reasons are below.'**
  String get statusDeclinedHelp;

  /// No description provided for @statusCancelled.
  ///
  /// In en, this message translates to:
  /// **'Cancelled'**
  String get statusCancelled;

  /// No description provided for @statusCancelledHelp.
  ///
  /// In en, this message translates to:
  /// **'You cancelled this request.'**
  String get statusCancelledHelp;

  /// No description provided for @statusExpired.
  ///
  /// In en, this message translates to:
  /// **'Time is over'**
  String get statusExpired;

  /// No description provided for @statusExpiredHelp.
  ///
  /// In en, this message translates to:
  /// **'This request ended by itself. You can make a new one.'**
  String get statusExpiredHelp;

  /// No description provided for @statusRefunded.
  ///
  /// In en, this message translates to:
  /// **'Not paid out'**
  String get statusRefunded;

  /// No description provided for @statusRefundedHelp.
  ///
  /// In en, this message translates to:
  /// **'The money did not come together, so there is no loan. Everyone gets their money back.'**
  String get statusRefundedHelp;

  /// No description provided for @statusOpen.
  ///
  /// In en, this message translates to:
  /// **'Open'**
  String get statusOpen;

  /// No description provided for @statusOpenHelp.
  ///
  /// In en, this message translates to:
  /// **'No money has moved. You confirm every loan yourself.'**
  String get statusOpenHelp;

  /// No description provided for @statusUsedUp.
  ///
  /// In en, this message translates to:
  /// **'Fully pledged'**
  String get statusUsedUp;

  /// No description provided for @statusUsedUpHelp.
  ///
  /// In en, this message translates to:
  /// **'All of this amount is promised to borrowers.'**
  String get statusUsedUpHelp;

  /// No description provided for @reasonUnknown.
  ///
  /// In en, this message translates to:
  /// **'We have no information for one of our checks.'**
  String get reasonUnknown;

  /// No description provided for @reasonR01.
  ///
  /// In en, this message translates to:
  /// **'Your identity is not approved yet.'**
  String get reasonR01;

  /// No description provided for @reasonR02.
  ///
  /// In en, this message translates to:
  /// **'Borrowers must be between {min} and {max} years old.'**
  String reasonR02(String min, String max);

  /// No description provided for @reasonR03.
  ///
  /// In en, this message translates to:
  /// **'You are on the credit blacklist.'**
  String get reasonR03;

  /// No description provided for @reasonR04.
  ///
  /// In en, this message translates to:
  /// **'Your credit score is below the level needed today.'**
  String get reasonR04;

  /// No description provided for @reasonR05.
  ///
  /// In en, this message translates to:
  /// **'You have a loan elsewhere that is more than {days} days late.'**
  String reasonR05(String days);

  /// No description provided for @reasonR06.
  ///
  /// In en, this message translates to:
  /// **'This loan would take you over your borrowing limit.'**
  String get reasonR06;

  /// No description provided for @reasonR07.
  ///
  /// In en, this message translates to:
  /// **'The loan must run between {min} and {max} months.'**
  String reasonR07(String min, String max);

  /// No description provided for @reasonR08.
  ///
  /// In en, this message translates to:
  /// **'The interest rate is above the allowed maximum.'**
  String get reasonR08;

  /// No description provided for @reasonR09.
  ///
  /// In en, this message translates to:
  /// **'All your instalments together would take more than {percent}% of your income.'**
  String reasonR09(String percent);

  /// No description provided for @reasonR10.
  ///
  /// In en, this message translates to:
  /// **'Your monthly income is below the minimum.'**
  String get reasonR10;

  /// No description provided for @reasonR11.
  ///
  /// In en, this message translates to:
  /// **'You have a late loan on this platform.'**
  String get reasonR11;

  /// No description provided for @reasonR12.
  ///
  /// In en, this message translates to:
  /// **'There is too little credit history to score you automatically.'**
  String get reasonR12;

  /// No description provided for @reasonR13.
  ///
  /// In en, this message translates to:
  /// **'Your instalments would take more than {percent}% of your income.'**
  String reasonR13(String percent);

  /// No description provided for @reasonR14.
  ///
  /// In en, this message translates to:
  /// **'You applied for credit many times in the last 90 days.'**
  String get reasonR14;

  /// No description provided for @reasonR15.
  ///
  /// In en, this message translates to:
  /// **'You already have more than {count} active loans.'**
  String reasonR15(String count);

  /// No description provided for @reasonR16.
  ///
  /// In en, this message translates to:
  /// **'We could not confirm your income automatically.'**
  String get reasonR16;

  /// No description provided for @reasonBankName.
  ///
  /// In en, this message translates to:
  /// **'The name on your bank account does not match your ID closely enough.'**
  String get reasonBankName;

  /// No description provided for @reasonPhone.
  ///
  /// In en, this message translates to:
  /// **'This phone is linked to another account.'**
  String get reasonPhone;

  /// No description provided for @reasonPoints.
  ///
  /// In en, this message translates to:
  /// **'Too few points in total.'**
  String get reasonPoints;

  /// No description provided for @reasonNoScore.
  ///
  /// In en, this message translates to:
  /// **'There is no credit score.'**
  String get reasonNoScore;

  /// No description provided for @reasonAmount.
  ///
  /// In en, this message translates to:
  /// **'Our team checks every request above NPR {amount}.'**
  String reasonAmount(String amount);

  /// No description provided for @reasonAlways.
  ///
  /// In en, this message translates to:
  /// **'Our team checks every request at the moment.'**
  String get reasonAlways;

  /// No description provided for @reasonL1.
  ///
  /// In en, this message translates to:
  /// **'Your account is not approved or is blocked.'**
  String get reasonL1;

  /// No description provided for @reasonL2.
  ///
  /// In en, this message translates to:
  /// **'This would take you over the lending limit of NPR {amount}.'**
  String reasonL2(String amount);

  /// No description provided for @reasonL3.
  ///
  /// In en, this message translates to:
  /// **'For more than NPR {amount} we ask where the money comes from.'**
  String reasonL3(String amount);

  /// No description provided for @errorAmountLow.
  ///
  /// In en, this message translates to:
  /// **'This amount is too small.'**
  String get errorAmountLow;

  /// No description provided for @errorAmountHigh.
  ///
  /// In en, this message translates to:
  /// **'This is more than you can ask for.'**
  String get errorAmountHigh;

  /// No description provided for @errorTerm.
  ///
  /// In en, this message translates to:
  /// **'This number of months is not allowed.'**
  String get errorTerm;

  /// No description provided for @errorTooManyRequests.
  ///
  /// In en, this message translates to:
  /// **'You already have an open borrow request. Cancel it, or wait until it ends, before you ask again.'**
  String get errorTooManyRequests;

  /// No description provided for @errorRole.
  ///
  /// In en, this message translates to:
  /// **'Your account is not set up for this. Contact support.'**
  String get errorRole;

  /// No description provided for @errorRequestMoved.
  ///
  /// In en, this message translates to:
  /// **'This request has changed. Open it again to see where it is.'**
  String get errorRequestMoved;

  /// No description provided for @messagesTitle.
  ///
  /// In en, this message translates to:
  /// **'Messages'**
  String get messagesTitle;

  /// No description provided for @messagesHelp.
  ///
  /// In en, this message translates to:
  /// **'News about your requests, pledges and loans'**
  String get messagesHelp;

  /// No description provided for @noMessages.
  ///
  /// In en, this message translates to:
  /// **'You have no messages yet.'**
  String get noMessages;

  /// No description provided for @messageNew.
  ///
  /// In en, this message translates to:
  /// **'New'**
  String get messageNew;

  /// No description provided for @newMessages.
  ///
  /// In en, this message translates to:
  /// **'{count} new'**
  String newMessages(int count);

  /// No description provided for @messageBorrowApproved.
  ///
  /// In en, this message translates to:
  /// **'Your borrow request of {amount} is approved.'**
  String messageBorrowApproved(String amount);

  /// No description provided for @messageBorrowApprovedLess.
  ///
  /// In en, this message translates to:
  /// **'Your borrow request is approved for {amount} of {asked}.'**
  String messageBorrowApprovedLess(String amount, String asked);

  /// No description provided for @messageBorrowQuestion.
  ///
  /// In en, this message translates to:
  /// **'We have a question about your borrow request.'**
  String get messageBorrowQuestion;

  /// No description provided for @messageBorrowDeclined.
  ///
  /// In en, this message translates to:
  /// **'Your borrow request of {amount} is declined.'**
  String messageBorrowDeclined(String amount);

  /// No description provided for @messageLendApproved.
  ///
  /// In en, this message translates to:
  /// **'Your lend request of {amount} is open.'**
  String messageLendApproved(String amount);

  /// No description provided for @messageLendApprovedLess.
  ///
  /// In en, this message translates to:
  /// **'Your lend request is open for {amount} of {asked}.'**
  String messageLendApprovedLess(String amount, String asked);

  /// No description provided for @messageLendQuestion.
  ///
  /// In en, this message translates to:
  /// **'We have a question about your lend request.'**
  String get messageLendQuestion;

  /// No description provided for @messageLendDeclined.
  ///
  /// In en, this message translates to:
  /// **'Your lend request of {amount} is declined.'**
  String messageLendDeclined(String amount);

  /// No description provided for @askedAmount.
  ///
  /// In en, this message translates to:
  /// **'You asked for'**
  String get askedAmount;

  /// No description provided for @questionTitle.
  ///
  /// In en, this message translates to:
  /// **'Our question'**
  String get questionTitle;

  /// No description provided for @answerLabel.
  ///
  /// In en, this message translates to:
  /// **'Your answer'**
  String get answerLabel;

  /// No description provided for @answerHelp.
  ///
  /// In en, this message translates to:
  /// **'You can add up to 3 files, for example a payslip or bank statement. Photo or PDF, 5 MB each.'**
  String get answerHelp;

  /// No description provided for @yourAnswer.
  ///
  /// In en, this message translates to:
  /// **'Your answer'**
  String get yourAnswer;

  /// No description provided for @sendAnswer.
  ///
  /// In en, this message translates to:
  /// **'Send answer'**
  String get sendAnswer;

  /// No description provided for @removeFile.
  ///
  /// In en, this message translates to:
  /// **'Remove file'**
  String get removeFile;

  /// No description provided for @fileNumber.
  ///
  /// In en, this message translates to:
  /// **'File {number}'**
  String fileNumber(int number);

  /// No description provided for @filesAdded.
  ///
  /// In en, this message translates to:
  /// **'Files added: {count}'**
  String filesAdded(int count);

  /// No description provided for @errorFileSize.
  ///
  /// In en, this message translates to:
  /// **'Each file must be 5 MB or smaller.'**
  String get errorFileSize;

  /// No description provided for @errorFileType.
  ///
  /// In en, this message translates to:
  /// **'Use a PDF, or a JPEG or PNG photo.'**
  String get errorFileType;

  /// No description provided for @errorTooManyFiles.
  ///
  /// In en, this message translates to:
  /// **'Add at most 3 files.'**
  String get errorTooManyFiles;

  /// No description provided for @errorFileAccess.
  ///
  /// In en, this message translates to:
  /// **'Could not open this file. Check the app\'s permissions, or try another file.'**
  String get errorFileAccess;

  /// No description provided for @cancelLendBody.
  ///
  /// In en, this message translates to:
  /// **'This cannot be undone. Pledges you already made stay.'**
  String get cancelLendBody;

  /// No description provided for @findLoans.
  ///
  /// In en, this message translates to:
  /// **'Find loans'**
  String get findLoans;

  /// No description provided for @findLoansHelp.
  ///
  /// In en, this message translates to:
  /// **'See who needs a loan, and choose yourself'**
  String get findLoansHelp;

  /// No description provided for @myPledges.
  ///
  /// In en, this message translates to:
  /// **'My pledges'**
  String get myPledges;

  /// No description provided for @myPledgesHelp.
  ///
  /// In en, this message translates to:
  /// **'What you promised to lend'**
  String get myPledgesHelp;

  /// No description provided for @noPledges.
  ///
  /// In en, this message translates to:
  /// **'You have no pledges yet.'**
  String get noPledges;

  /// No description provided for @filterTitle.
  ///
  /// In en, this message translates to:
  /// **'Filter'**
  String get filterTitle;

  /// No description provided for @filterGrade.
  ///
  /// In en, this message translates to:
  /// **'Grade'**
  String get filterGrade;

  /// No description provided for @filterAmount.
  ///
  /// In en, this message translates to:
  /// **'Loan amount'**
  String get filterAmount;

  /// No description provided for @filterMonths.
  ///
  /// In en, this message translates to:
  /// **'Length'**
  String get filterMonths;

  /// No description provided for @filterAny.
  ///
  /// In en, this message translates to:
  /// **'All'**
  String get filterAny;

  /// No description provided for @upToAmount.
  ///
  /// In en, this message translates to:
  /// **'Up to {amount}'**
  String upToAmount(String amount);

  /// No description provided for @upToMonths.
  ///
  /// In en, this message translates to:
  /// **'Up to {count} months'**
  String upToMonths(int count);

  /// No description provided for @noLoans.
  ///
  /// In en, this message translates to:
  /// **'No loan is open for lenders right now. Look again later, or change the filter.'**
  String get noLoans;

  /// No description provided for @needLendRequest.
  ///
  /// In en, this message translates to:
  /// **'Make a lend request first. It says how much you want to lend and which loans you accept.'**
  String get needLendRequest;

  /// No description provided for @makeLendRequest.
  ///
  /// In en, this message translates to:
  /// **'Make a lend request'**
  String get makeLendRequest;

  /// No description provided for @suggestedLoans.
  ///
  /// In en, this message translates to:
  /// **'Loans that fit'**
  String get suggestedLoans;

  /// No description provided for @suggestedLoansHelp.
  ///
  /// In en, this message translates to:
  /// **'Only suggestions. You decide about each one yourself.'**
  String get suggestedLoansHelp;

  /// No description provided for @noMatches.
  ///
  /// In en, this message translates to:
  /// **'No open loan fits this request right now.'**
  String get noMatches;

  /// No description provided for @stillNeeded.
  ///
  /// In en, this message translates to:
  /// **'{amount} still needed'**
  String stillNeeded(String amount);

  /// No description provided for @pledgedPart.
  ///
  /// In en, this message translates to:
  /// **'{pledged} of {amount} promised'**
  String pledgedPart(String pledged, String amount);

  /// No description provided for @gradeName.
  ///
  /// In en, this message translates to:
  /// **'Grade {grade}'**
  String gradeName(String grade);

  /// No description provided for @gradeNoHistory.
  ///
  /// In en, this message translates to:
  /// **'No credit history'**
  String get gradeNoHistory;

  /// No description provided for @doesNotFit.
  ///
  /// In en, this message translates to:
  /// **'Does not fit your lend request'**
  String get doesNotFit;

  /// No description provided for @loanFor.
  ///
  /// In en, this message translates to:
  /// **'Loan for {name}'**
  String loanFor(String name);

  /// No description provided for @whyGrade.
  ///
  /// In en, this message translates to:
  /// **'Why this grade'**
  String get whyGrade;

  /// No description provided for @whyGradeHelp.
  ///
  /// In en, this message translates to:
  /// **'How strong each part is. We do not show the borrower\'s own numbers.'**
  String get whyGradeHelp;

  /// No description provided for @strengthR19.
  ///
  /// In en, this message translates to:
  /// **'Credit score'**
  String get strengthR19;

  /// No description provided for @strengthR20.
  ///
  /// In en, this message translates to:
  /// **'Room in the monthly budget'**
  String get strengthR20;

  /// No description provided for @strengthR21.
  ///
  /// In en, this message translates to:
  /// **'Steady work or business'**
  String get strengthR21;

  /// No description provided for @strengthR22.
  ///
  /// In en, this message translates to:
  /// **'Pays on time'**
  String get strengthR22;

  /// No description provided for @strengthR23.
  ///
  /// In en, this message translates to:
  /// **'Money kept in the bank'**
  String get strengthR23;

  /// No description provided for @strengthR24.
  ///
  /// In en, this message translates to:
  /// **'Saves regularly'**
  String get strengthR24;

  /// No description provided for @strengthR25.
  ///
  /// In en, this message translates to:
  /// **'Loans repaid here'**
  String get strengthR25;

  /// No description provided for @levelStrong.
  ///
  /// In en, this message translates to:
  /// **'Strong'**
  String get levelStrong;

  /// No description provided for @levelFair.
  ///
  /// In en, this message translates to:
  /// **'Fair'**
  String get levelFair;

  /// No description provided for @levelWeak.
  ///
  /// In en, this message translates to:
  /// **'Weak'**
  String get levelWeak;

  /// No description provided for @levelUnknown.
  ///
  /// In en, this message translates to:
  /// **'Nothing known'**
  String get levelUnknown;

  /// No description provided for @pledgeTitle.
  ///
  /// In en, this message translates to:
  /// **'Your pledge'**
  String get pledgeTitle;

  /// No description provided for @pledgeRisk.
  ///
  /// In en, this message translates to:
  /// **'You can lose all of this money. If the borrower stops paying, nobody pays you back for them.'**
  String get pledgeRisk;

  /// No description provided for @pledgeAccept.
  ///
  /// In en, this message translates to:
  /// **'I understand that I can lose all of this money.'**
  String get pledgeAccept;

  /// No description provided for @pledgeNoMoney.
  ///
  /// In en, this message translates to:
  /// **'A pledge is a promise. No money moves now.'**
  String get pledgeNoMoney;

  /// No description provided for @pledgeButton.
  ///
  /// In en, this message translates to:
  /// **'Pledge'**
  String get pledgeButton;

  /// No description provided for @pledgeConfirmTitle.
  ///
  /// In en, this message translates to:
  /// **'Pledge {amount}?'**
  String pledgeConfirmTitle(String amount);

  /// No description provided for @keepLooking.
  ///
  /// In en, this message translates to:
  /// **'Go back'**
  String get keepLooking;

  /// No description provided for @limitBorrower.
  ///
  /// In en, this message translates to:
  /// **'This is the most you can lend to one borrower.'**
  String get limitBorrower;

  /// No description provided for @limitLendRequest.
  ///
  /// In en, this message translates to:
  /// **'This is what your lend request has left.'**
  String get limitLendRequest;

  /// No description provided for @limitLeft.
  ///
  /// In en, this message translates to:
  /// **'This is all the loan still needs.'**
  String get limitLeft;

  /// No description provided for @limitRest.
  ///
  /// In en, this message translates to:
  /// **'Take all that is still needed, or leave at least {amount} for others.'**
  String limitRest(String amount);

  /// No description provided for @lendLeft.
  ///
  /// In en, this message translates to:
  /// **'Not pledged yet'**
  String get lendLeft;

  /// No description provided for @promisedSoFar.
  ///
  /// In en, this message translates to:
  /// **'Promised by lenders'**
  String get promisedSoFar;

  /// No description provided for @lendersSee.
  ///
  /// In en, this message translates to:
  /// **'If we approve this, lenders see your first name, the purpose, the loan, your grade and how strong each part of your score is. They never see your phone number, address, ID or income.'**
  String get lendersSee;

  /// No description provided for @pledgeActive.
  ///
  /// In en, this message translates to:
  /// **'Promised'**
  String get pledgeActive;

  /// No description provided for @pledgeActiveHelp.
  ///
  /// In en, this message translates to:
  /// **'This loan is still looking for lenders. No money has moved.'**
  String get pledgeActiveHelp;

  /// No description provided for @pledgeFull.
  ///
  /// In en, this message translates to:
  /// **'Loan is full'**
  String get pledgeFull;

  /// No description provided for @pledgeFullHelp.
  ///
  /// In en, this message translates to:
  /// **'Lenders have promised the whole amount. Everyone signs the agreement now. No money has moved.'**
  String get pledgeFullHelp;

  /// No description provided for @pledgeCancelled.
  ///
  /// In en, this message translates to:
  /// **'Cancelled'**
  String get pledgeCancelled;

  /// No description provided for @pledgeCancelledHelp.
  ///
  /// In en, this message translates to:
  /// **'You cancelled this pledge. No money moved.'**
  String get pledgeCancelledHelp;

  /// No description provided for @pledgeReturned.
  ///
  /// In en, this message translates to:
  /// **'Loan did not happen'**
  String get pledgeReturned;

  /// No description provided for @pledgeReturnedHelp.
  ///
  /// In en, this message translates to:
  /// **'No money moved, and the amount is free again.'**
  String get pledgeReturnedHelp;

  /// No description provided for @pledgeAmount.
  ///
  /// In en, this message translates to:
  /// **'You promised'**
  String get pledgeAmount;

  /// No description provided for @pledgedOn.
  ///
  /// In en, this message translates to:
  /// **'Promised on'**
  String get pledgedOn;

  /// No description provided for @cancelPledge.
  ///
  /// In en, this message translates to:
  /// **'Cancel pledge'**
  String get cancelPledge;

  /// No description provided for @cancelPledgeTitle.
  ///
  /// In en, this message translates to:
  /// **'Cancel this pledge?'**
  String get cancelPledgeTitle;

  /// No description provided for @cancelPledgeBody.
  ///
  /// In en, this message translates to:
  /// **'The amount goes back to your lend request.'**
  String get cancelPledgeBody;

  /// No description provided for @messageBorrowFilled.
  ///
  /// In en, this message translates to:
  /// **'Lenders have promised all {amount} of your loan. Read and sign the agreement now.'**
  String messageBorrowFilled(String amount);

  /// No description provided for @messageBorrowExpired.
  ///
  /// In en, this message translates to:
  /// **'Your loan of {amount} did not get enough lenders in time.'**
  String messageBorrowExpired(String amount);

  /// No description provided for @messagePledgeFilled.
  ///
  /// In en, this message translates to:
  /// **'The loan you promised {amount} for has enough lenders. Read and sign the agreement now.'**
  String messagePledgeFilled(String amount);

  /// No description provided for @messagePledgeReturned.
  ///
  /// In en, this message translates to:
  /// **'The loan you promised {amount} for will not happen. No money was moved.'**
  String messagePledgeReturned(String amount);

  /// No description provided for @errorLendRequestNeeded.
  ///
  /// In en, this message translates to:
  /// **'Make a lend request first. It must be open before you can pledge.'**
  String get errorLendRequestNeeded;

  /// No description provided for @errorDoesNotFit.
  ///
  /// In en, this message translates to:
  /// **'This loan has a lower grade or a longer time than your lend request accepts.'**
  String get errorDoesNotFit;

  /// No description provided for @errorAlreadyPledged.
  ///
  /// In en, this message translates to:
  /// **'You already have a pledge for this loan. Cancel it first to change the amount.'**
  String get errorAlreadyPledged;

  /// No description provided for @errorListingFull.
  ///
  /// In en, this message translates to:
  /// **'Other lenders were quicker and have promised all of this loan.'**
  String get errorListingFull;

  /// No description provided for @errorListingClosed.
  ///
  /// In en, this message translates to:
  /// **'This loan is no longer open for lenders.'**
  String get errorListingClosed;

  /// No description provided for @errorOwnListing.
  ///
  /// In en, this message translates to:
  /// **'You cannot lend to yourself.'**
  String get errorOwnListing;

  /// No description provided for @errorBorrowerCap.
  ///
  /// In en, this message translates to:
  /// **'This is more than you can lend to one borrower.'**
  String get errorBorrowerCap;

  /// No description provided for @errorLendRequestLeft.
  ///
  /// In en, this message translates to:
  /// **'This is more than your lend request has left.'**
  String get errorLendRequestLeft;

  /// No description provided for @errorAmountLeft.
  ///
  /// In en, this message translates to:
  /// **'The loan needs less than this now. Look at the new amount.'**
  String get errorAmountLeft;

  /// No description provided for @errorSmallRest.
  ///
  /// In en, this message translates to:
  /// **'Too little would be left for another lender. Take all that is still needed, or leave more.'**
  String get errorSmallRest;

  /// No description provided for @errorCannotCancelPledge.
  ///
  /// In en, this message translates to:
  /// **'This pledge can no longer be cancelled.'**
  String get errorCannotCancelPledge;

  /// No description provided for @errorPurposeNumber.
  ///
  /// In en, this message translates to:
  /// **'Leave out phone and ID numbers. Lenders see what you write here.'**
  String get errorPurposeNumber;

  /// No description provided for @errorNotFound.
  ///
  /// In en, this message translates to:
  /// **'This is no longer open.'**
  String get errorNotFound;

  /// No description provided for @borrowerLabel.
  ///
  /// In en, this message translates to:
  /// **'Borrower'**
  String get borrowerLabel;

  /// No description provided for @pledgeSigned.
  ///
  /// In en, this message translates to:
  /// **'Everyone has signed'**
  String get pledgeSigned;

  /// No description provided for @pledgeSignedHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower pays the platform fee first. Then we ask you to send your share.'**
  String get pledgeSignedHelp;

  /// No description provided for @readAndSign.
  ///
  /// In en, this message translates to:
  /// **'Read and sign'**
  String get readAndSign;

  /// No description provided for @seeAgreement.
  ///
  /// In en, this message translates to:
  /// **'See the agreement'**
  String get seeAgreement;

  /// No description provided for @agreementTitle.
  ///
  /// In en, this message translates to:
  /// **'The agreement'**
  String get agreementTitle;

  /// No description provided for @agreementHelp.
  ///
  /// In en, this message translates to:
  /// **'Read it, then sign with a code we send to your phone.'**
  String get agreementHelp;

  /// No description provided for @agreementSignedHelp.
  ///
  /// In en, this message translates to:
  /// **'You have signed. We wait for the others.'**
  String get agreementSignedHelp;

  /// No description provided for @agreementDoneHelp.
  ///
  /// In en, this message translates to:
  /// **'Everyone has signed.'**
  String get agreementDoneHelp;

  /// No description provided for @agreementOverHelp.
  ///
  /// In en, this message translates to:
  /// **'This agreement is no longer open.'**
  String get agreementOverHelp;

  /// No description provided for @youAre.
  ///
  /// In en, this message translates to:
  /// **'You are'**
  String get youAre;

  /// No description provided for @theBorrower.
  ///
  /// In en, this message translates to:
  /// **'The borrower'**
  String get theBorrower;

  /// No description provided for @lenderNumber.
  ///
  /// In en, this message translates to:
  /// **'Lender {number}'**
  String lenderNumber(int number);

  /// No description provided for @signerIsYou.
  ///
  /// In en, this message translates to:
  /// **'{name} (you)'**
  String signerIsYou(String name);

  /// No description provided for @yourShare.
  ///
  /// In en, this message translates to:
  /// **'Your share'**
  String get yourShare;

  /// No description provided for @signUntil.
  ///
  /// In en, this message translates to:
  /// **'Last day to sign'**
  String get signUntil;

  /// No description provided for @whoSigned.
  ///
  /// In en, this message translates to:
  /// **'Who has signed'**
  String get whoSigned;

  /// No description provided for @signed.
  ///
  /// In en, this message translates to:
  /// **'Signed'**
  String get signed;

  /// No description provided for @notSigned.
  ///
  /// In en, this message translates to:
  /// **'Not yet'**
  String get notSigned;

  /// No description provided for @readAgreement.
  ///
  /// In en, this message translates to:
  /// **'Read the agreement'**
  String get readAgreement;

  /// No description provided for @openItFirst.
  ///
  /// In en, this message translates to:
  /// **'Open the agreement first. Then you can tick the box.'**
  String get openItFirst;

  /// No description provided for @haveRead.
  ///
  /// In en, this message translates to:
  /// **'I have read the agreement and I agree.'**
  String get haveRead;

  /// No description provided for @sendSigningCode.
  ///
  /// In en, this message translates to:
  /// **'Send me a code'**
  String get sendSigningCode;

  /// No description provided for @codeSentHelp.
  ///
  /// In en, this message translates to:
  /// **'We sent a 6-digit code to your phone. It works for this agreement only.'**
  String get codeSentHelp;

  /// No description provided for @sendAnotherCode.
  ///
  /// In en, this message translates to:
  /// **'Send another code'**
  String get sendAnotherCode;

  /// No description provided for @signButton.
  ///
  /// In en, this message translates to:
  /// **'Sign'**
  String get signButton;

  /// No description provided for @pdfFailed.
  ///
  /// In en, this message translates to:
  /// **'This file could not be shown.'**
  String get pdfFailed;

  /// No description provided for @messageBorrowSign.
  ///
  /// In en, this message translates to:
  /// **'Please sign the agreement for your loan of {amount}. The last day is {until}.'**
  String messageBorrowSign(String amount, String until);

  /// No description provided for @messagePledgeSign.
  ///
  /// In en, this message translates to:
  /// **'Please sign the agreement for the loan you promised {amount} for. The last day is {until}.'**
  String messagePledgeSign(String amount, String until);

  /// No description provided for @messageBorrowSigned.
  ///
  /// In en, this message translates to:
  /// **'Everyone has signed the agreement for your loan of {amount}. Next, you pay the platform fee.'**
  String messageBorrowSigned(String amount);

  /// No description provided for @messagePledgeSigned.
  ///
  /// In en, this message translates to:
  /// **'Everyone has signed the agreement for the loan you promised {amount} for.'**
  String messagePledgeSigned(String amount);

  /// No description provided for @messageBorrowUnsigned.
  ///
  /// In en, this message translates to:
  /// **'Not everyone signed the agreement for your loan of {amount} in time.'**
  String messageBorrowUnsigned(String amount);

  /// No description provided for @errorAgreementNotReady.
  ///
  /// In en, this message translates to:
  /// **'The agreement is not ready yet. Try again in a moment.'**
  String get errorAgreementNotReady;

  /// No description provided for @errorAgreementChanged.
  ///
  /// In en, this message translates to:
  /// **'Something is wrong with this file, so nobody can sign it. Contact support.'**
  String get errorAgreementChanged;

  /// No description provided for @errorSigningClosed.
  ///
  /// In en, this message translates to:
  /// **'This agreement can no longer be signed.'**
  String get errorSigningClosed;

  /// No description provided for @errorRateNotAllowed.
  ///
  /// In en, this message translates to:
  /// **'The interest of this loan is above the highest rate allowed today, so it cannot be signed.'**
  String get errorRateNotAllowed;

  /// No description provided for @errorAlreadySigned.
  ///
  /// In en, this message translates to:
  /// **'You have already signed this agreement.'**
  String get errorAlreadySigned;

  /// No description provided for @statusFeeHelp.
  ///
  /// In en, this message translates to:
  /// **'Everyone has signed. Pay the platform fee, then the lenders send their money.'**
  String get statusFeeHelp;

  /// No description provided for @payTitle.
  ///
  /// In en, this message translates to:
  /// **'Your payment'**
  String get payTitle;

  /// No description provided for @sendShare.
  ///
  /// In en, this message translates to:
  /// **'Send {amount} now'**
  String sendShare(String amount);

  /// No description provided for @payFee.
  ///
  /// In en, this message translates to:
  /// **'Pay the fee of {amount}'**
  String payFee(String amount);

  /// No description provided for @payLastDay.
  ///
  /// In en, this message translates to:
  /// **'Last day: {date}'**
  String payLastDay(String date);

  /// No description provided for @sendShareBody.
  ///
  /// In en, this message translates to:
  /// **'The money goes from your bank account to an escrow account, and from there to the borrower. If the loan does not happen, you get it back.'**
  String get sendShareBody;

  /// No description provided for @payFeeBody.
  ///
  /// In en, this message translates to:
  /// **'The money goes from your bank account to the platform. If the loan does not happen, you get it back.'**
  String get payFeeBody;

  /// No description provided for @sendYes.
  ///
  /// In en, this message translates to:
  /// **'Send'**
  String get sendYes;

  /// No description provided for @payYes.
  ///
  /// In en, this message translates to:
  /// **'Pay'**
  String get payYes;

  /// No description provided for @feeCancelled.
  ///
  /// In en, this message translates to:
  /// **'The last payment did not work. You can try again.'**
  String get feeCancelled;

  /// No description provided for @payAsked.
  ///
  /// In en, this message translates to:
  /// **'Your {amount} is on its way. We wait for the confirmation.'**
  String payAsked(String amount);

  /// No description provided for @lookAgain.
  ///
  /// In en, this message translates to:
  /// **'Look again'**
  String get lookAgain;

  /// No description provided for @shareArrived.
  ///
  /// In en, this message translates to:
  /// **'Your {amount} has arrived. We wait for the other lenders.'**
  String shareArrived(String amount);

  /// No description provided for @feePaid.
  ///
  /// In en, this message translates to:
  /// **'You paid the fee of {amount}.'**
  String feePaid(String amount);

  /// No description provided for @shareFailed.
  ///
  /// In en, this message translates to:
  /// **'Your transfer of {amount} failed. No money left your bank account.'**
  String shareFailed(String amount);

  /// No description provided for @payRefunding.
  ///
  /// In en, this message translates to:
  /// **'Your {amount} is on its way back to you.'**
  String payRefunding(String amount);

  /// No description provided for @payRefunded.
  ///
  /// In en, this message translates to:
  /// **'Your {amount} was paid back to you.'**
  String payRefunded(String amount);

  /// No description provided for @pledgeSend.
  ///
  /// In en, this message translates to:
  /// **'Send your share'**
  String get pledgeSend;

  /// No description provided for @pledgeSendHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower has paid the fee. Now every lender sends their share.'**
  String get pledgeSendHelp;

  /// No description provided for @pledgeSent.
  ///
  /// In en, this message translates to:
  /// **'Share sent'**
  String get pledgeSent;

  /// No description provided for @pledgeSentHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower is paid when every share has arrived.'**
  String get pledgeSentHelp;

  /// No description provided for @pledgeLent.
  ///
  /// In en, this message translates to:
  /// **'Lent'**
  String get pledgeLent;

  /// No description provided for @pledgeLentHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower was paid. This part of the loan is yours.'**
  String get pledgeLentHelp;

  /// No description provided for @pledgeBackHelp.
  ///
  /// In en, this message translates to:
  /// **'There is no loan. Below you see where your money is.'**
  String get pledgeBackHelp;

  /// No description provided for @messageBorrowFee.
  ///
  /// In en, this message translates to:
  /// **'Please pay the platform fee of {amount}. The last day is {until}.'**
  String messageBorrowFee(String amount, String until);

  /// No description provided for @messageBorrowPaid.
  ///
  /// In en, this message translates to:
  /// **'{amount} was sent to your bank account. Your loan has started.'**
  String messageBorrowPaid(String amount);

  /// No description provided for @messageBorrowRefunded.
  ///
  /// In en, this message translates to:
  /// **'Your loan of {amount} will not happen. If you paid the platform fee, you get it back.'**
  String messageBorrowRefunded(String amount);

  /// No description provided for @messagePledgeSend.
  ///
  /// In en, this message translates to:
  /// **'Please send {amount} for the loan you promised it for. The last day is {until}.'**
  String messagePledgeSend(String amount, String until);

  /// No description provided for @messagePledgeLent.
  ///
  /// In en, this message translates to:
  /// **'The borrower was paid. {amount} of the loan is yours now.'**
  String messagePledgeLent(String amount);

  /// No description provided for @messagePledgeFailed.
  ///
  /// In en, this message translates to:
  /// **'Your transfer of {amount} failed, so the loan will not happen. No money left your bank account.'**
  String messagePledgeFailed(String amount);

  /// No description provided for @messagePledgeRefund.
  ///
  /// In en, this message translates to:
  /// **'The loan will not happen. Your {amount} is on its way back to you.'**
  String messagePledgeRefund(String amount);

  /// No description provided for @messagePledgeRefunded.
  ///
  /// In en, this message translates to:
  /// **'{amount} is back in your bank account.'**
  String messagePledgeRefunded(String amount);

  /// No description provided for @errorPaymentNotDue.
  ///
  /// In en, this message translates to:
  /// **'This payment is not needed now. Open the page again to see where it is.'**
  String get errorPaymentNotDue;

  /// No description provided for @myLoans.
  ///
  /// In en, this message translates to:
  /// **'My loans'**
  String get myLoans;

  /// No description provided for @myLoansHelp.
  ///
  /// In en, this message translates to:
  /// **'What you owe, and paying it back'**
  String get myLoansHelp;

  /// No description provided for @noMyLoans.
  ///
  /// In en, this message translates to:
  /// **'You have no loans yet. A loan starts when the money is in your bank account.'**
  String get noMyLoans;

  /// No description provided for @loanTitle.
  ///
  /// In en, this message translates to:
  /// **'The loan'**
  String get loanTitle;

  /// No description provided for @loanActive.
  ///
  /// In en, this message translates to:
  /// **'Running'**
  String get loanActive;

  /// No description provided for @loanActiveHelp.
  ///
  /// In en, this message translates to:
  /// **'Pay each instalment on its day or before.'**
  String get loanActiveHelp;

  /// No description provided for @loanLate.
  ///
  /// In en, this message translates to:
  /// **'Payment is late'**
  String get loanLate;

  /// No description provided for @loanLateHelp.
  ///
  /// In en, this message translates to:
  /// **'An instalment was not paid on its day. Please pay it as soon as you can.'**
  String get loanLateHelp;

  /// No description provided for @loanDefaulted.
  ///
  /// In en, this message translates to:
  /// **'Very late'**
  String get loanDefaulted;

  /// No description provided for @loanDefaultedHelp.
  ///
  /// In en, this message translates to:
  /// **'Your payments are late for a long time. Please pay as soon as you can. One instalment at a time is fine.'**
  String get loanDefaultedHelp;

  /// No description provided for @loanWrittenOff.
  ///
  /// In en, this message translates to:
  /// **'Written off'**
  String get loanWrittenOff;

  /// No description provided for @loanWrittenOffHelp.
  ///
  /// In en, this message translates to:
  /// **'Your lenders count this money as lost. You still owe it, and you can still pay it here.'**
  String get loanWrittenOffHelp;

  /// No description provided for @loanWrittenOffPaidHelp.
  ///
  /// In en, this message translates to:
  /// **'This loan was written off, but you have paid back all of it since. Nothing is owed any more.'**
  String get loanWrittenOffPaidHelp;

  /// No description provided for @loanClosed.
  ///
  /// In en, this message translates to:
  /// **'Paid back'**
  String get loanClosed;

  /// No description provided for @loanClosedHelp.
  ///
  /// In en, this message translates to:
  /// **'You have paid back the whole loan. Nothing is owed any more.'**
  String get loanClosedHelp;

  /// No description provided for @lentActiveHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower pays once a month. You get your part each time.'**
  String get lentActiveHelp;

  /// No description provided for @lentLateHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower has not paid an instalment on its day.'**
  String get lentLateHelp;

  /// No description provided for @lentDefaulted.
  ///
  /// In en, this message translates to:
  /// **'Defaulted'**
  String get lentDefaulted;

  /// No description provided for @lentDefaultedHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower has not paid for a long time. You may lose the money that is still out.'**
  String get lentDefaultedHelp;

  /// No description provided for @lentWrittenOffHelp.
  ///
  /// In en, this message translates to:
  /// **'This loan was given up, so the money under \"Lost\" is gone. If the borrower still pays, you get your part.'**
  String get lentWrittenOffHelp;

  /// No description provided for @lentClosedHelp.
  ///
  /// In en, this message translates to:
  /// **'The borrower has paid back the whole loan.'**
  String get lentClosedHelp;

  /// No description provided for @instalmentPaid.
  ///
  /// In en, this message translates to:
  /// **'Paid'**
  String get instalmentPaid;

  /// No description provided for @instalmentUnderWay.
  ///
  /// In en, this message translates to:
  /// **'On its way'**
  String get instalmentUnderWay;

  /// No description provided for @instalmentLate.
  ///
  /// In en, this message translates to:
  /// **'Late'**
  String get instalmentLate;

  /// No description provided for @instalmentOpen.
  ///
  /// In en, this message translates to:
  /// **'To pay'**
  String get instalmentOpen;

  /// No description provided for @instalmentNotNeeded.
  ///
  /// In en, this message translates to:
  /// **'Not needed'**
  String get instalmentNotNeeded;

  /// No description provided for @instalmentNumber.
  ///
  /// In en, this message translates to:
  /// **'Instalment {number}'**
  String instalmentNumber(int number);

  /// No description provided for @nextPayment.
  ///
  /// In en, this message translates to:
  /// **'Next payment'**
  String get nextPayment;

  /// No description provided for @nextPaymentLine.
  ///
  /// In en, this message translates to:
  /// **'Next: {amount} on {date}'**
  String nextPaymentLine(String amount, String date);

  /// No description provided for @dueDate.
  ///
  /// In en, this message translates to:
  /// **'Due date'**
  String get dueDate;

  /// No description provided for @payNow.
  ///
  /// In en, this message translates to:
  /// **'Pay {amount} now'**
  String payNow(String amount);

  /// No description provided for @payQuestion.
  ///
  /// In en, this message translates to:
  /// **'Pay {amount}?'**
  String payQuestion(String amount);

  /// No description provided for @payInstalmentBody.
  ///
  /// In en, this message translates to:
  /// **'The money goes from your bank account to an escrow account, and from there to your lenders.'**
  String get payInstalmentBody;

  /// No description provided for @paymentLate.
  ///
  /// In en, this message translates to:
  /// **'This was due on {date}. Please pay it as soon as you can.'**
  String paymentLate(String date);

  /// No description provided for @paymentOpensOn.
  ///
  /// In en, this message translates to:
  /// **'You can pay this from {date} on.'**
  String paymentOpensOn(String date);

  /// No description provided for @paymentFailedBefore.
  ///
  /// In en, this message translates to:
  /// **'The last payment did not work. No money left your bank account. You can try again.'**
  String get paymentFailedBefore;

  /// No description provided for @paidBackPart.
  ///
  /// In en, this message translates to:
  /// **'{paid} paid, {left} still to pay'**
  String paidBackPart(String paid, String left);

  /// No description provided for @loanTableNotReady.
  ///
  /// In en, this message translates to:
  /// **'Your payment table is being prepared. Look again in a moment.'**
  String get loanTableNotReady;

  /// No description provided for @payOffTitle.
  ///
  /// In en, this message translates to:
  /// **'Pay everything back early'**
  String get payOffTitle;

  /// No description provided for @payOffHelp.
  ///
  /// In en, this message translates to:
  /// **'You pay interest only up to today. Then the loan is closed.'**
  String get payOffHelp;

  /// No description provided for @payOffAsk.
  ///
  /// In en, this message translates to:
  /// **'See what it costs today'**
  String get payOffAsk;

  /// No description provided for @payOffBody.
  ///
  /// In en, this message translates to:
  /// **'{principal} of the loan and {interest} interest up to today. After this the loan is closed.'**
  String payOffBody(String principal, String interest);

  /// No description provided for @payOffFrom.
  ///
  /// In en, this message translates to:
  /// **'You paid an instalment before its day. You can pay everything back from {date} on.'**
  String payOffFrom(String date);

  /// No description provided for @paymentHistory.
  ///
  /// In en, this message translates to:
  /// **'What you have paid'**
  String get paymentHistory;

  /// No description provided for @wholeRest.
  ///
  /// In en, this message translates to:
  /// **'Everything that was left'**
  String get wholeRest;

  /// No description provided for @ofThisInterest.
  ///
  /// In en, this message translates to:
  /// **'Of this, {amount} is interest'**
  String ofThisInterest(String amount);

  /// No description provided for @allInstalments.
  ///
  /// In en, this message translates to:
  /// **'All instalments'**
  String get allInstalments;

  /// No description provided for @paidOutOn.
  ///
  /// In en, this message translates to:
  /// **'Paid out on'**
  String get paidOutOn;

  /// No description provided for @closedOn.
  ///
  /// In en, this message translates to:
  /// **'Paid back on'**
  String get closedOn;

  /// No description provided for @seeLoan.
  ///
  /// In en, this message translates to:
  /// **'See my loan'**
  String get seeLoan;

  /// No description provided for @seeEarnings.
  ///
  /// In en, this message translates to:
  /// **'See what came back'**
  String get seeEarnings;

  /// No description provided for @myEarnings.
  ///
  /// In en, this message translates to:
  /// **'My earnings'**
  String get myEarnings;

  /// No description provided for @myEarningsHelp.
  ///
  /// In en, this message translates to:
  /// **'What you lent, and what came back'**
  String get myEarningsHelp;

  /// No description provided for @noLentLoans.
  ///
  /// In en, this message translates to:
  /// **'You have not lent anything yet. A loan shows here when its borrower is paid.'**
  String get noLentLoans;

  /// No description provided for @lentLoans.
  ///
  /// In en, this message translates to:
  /// **'Your loans'**
  String get lentLoans;

  /// No description provided for @receivedSoFar.
  ///
  /// In en, this message translates to:
  /// **'{amount} received so far'**
  String receivedSoFar(String amount);

  /// No description provided for @totalLent.
  ///
  /// In en, this message translates to:
  /// **'Lent'**
  String get totalLent;

  /// No description provided for @totalReceived.
  ///
  /// In en, this message translates to:
  /// **'Received'**
  String get totalReceived;

  /// No description provided for @totalInterestEarned.
  ///
  /// In en, this message translates to:
  /// **'Of this, interest'**
  String get totalInterestEarned;

  /// No description provided for @totalToCome.
  ///
  /// In en, this message translates to:
  /// **'Still to come'**
  String get totalToCome;

  /// No description provided for @totalLate.
  ///
  /// In en, this message translates to:
  /// **'Of this, late'**
  String get totalLate;

  /// No description provided for @totalLost.
  ///
  /// In en, this message translates to:
  /// **'Lost'**
  String get totalLost;

  /// No description provided for @toComeRisk.
  ///
  /// In en, this message translates to:
  /// **'\"Still to come\" is what you get if every borrower pays. It is not certain: you can lose this money.'**
  String get toComeRisk;

  /// No description provided for @yourPart.
  ///
  /// In en, this message translates to:
  /// **'Your part of it'**
  String get yourPart;

  /// No description provided for @receivedPayments.
  ///
  /// In en, this message translates to:
  /// **'What came back'**
  String get receivedPayments;

  /// No description provided for @nothingReceived.
  ///
  /// In en, this message translates to:
  /// **'Nothing yet. The first payment comes a month after the payout.'**
  String get nothingReceived;

  /// No description provided for @messageLoanDueSoon.
  ///
  /// In en, this message translates to:
  /// **'Your next payment of {amount} is due on {until}.'**
  String messageLoanDueSoon(String amount, String until);

  /// No description provided for @messageLoanDueToday.
  ///
  /// In en, this message translates to:
  /// **'Your payment of {amount} is due today, {until}.'**
  String messageLoanDueToday(String amount, String until);

  /// No description provided for @messageLoanPaymentArrived.
  ///
  /// In en, this message translates to:
  /// **'Your payment of {amount} has arrived. Thank you.'**
  String messageLoanPaymentArrived(String amount);

  /// No description provided for @messageLoanPaymentFailed.
  ///
  /// In en, this message translates to:
  /// **'Your payment of {amount} did not work. No money left your bank account. Please try again.'**
  String messageLoanPaymentFailed(String amount);

  /// No description provided for @messageLoanClosed.
  ///
  /// In en, this message translates to:
  /// **'You have paid back your whole loan of {amount}. Thank you.'**
  String messageLoanClosed(String amount);

  /// No description provided for @messageLoanLate.
  ///
  /// In en, this message translates to:
  /// **'{amount} of your loan is late. The oldest payment was due on {until}. Please pay as soon as you can.'**
  String messageLoanLate(String amount, String until);

  /// No description provided for @messageLoanCaughtUp.
  ///
  /// In en, this message translates to:
  /// **'Thank you. Your late payments have arrived, and your loan is up to date.'**
  String get messageLoanCaughtUp;

  /// No description provided for @messageLoanDefaulted.
  ///
  /// In en, this message translates to:
  /// **'Your loan is more than {days} days late. Please pay as soon as you can. You can still pay one instalment at a time.'**
  String messageLoanDefaulted(String days);

  /// No description provided for @messageLoanWrittenOff.
  ///
  /// In en, this message translates to:
  /// **'Your lenders now count {amount} of your loan as lost. You still owe it, and you can still pay it in the app.'**
  String messageLoanWrittenOff(String amount);

  /// No description provided for @messageLentPaid.
  ///
  /// In en, this message translates to:
  /// **'{amount} is in your bank account: {principal} of the money you lent and {interest} interest.'**
  String messageLentPaid(String amount, String principal, String interest);

  /// No description provided for @messageLentClosed.
  ///
  /// In en, this message translates to:
  /// **'The borrower has paid back the whole loan that you lent {amount} for.'**
  String messageLentClosed(String amount);

  /// No description provided for @messageLentLate.
  ///
  /// In en, this message translates to:
  /// **'The borrower has not paid the instalment of {until} for the loan you lent {amount} for. We remind them. You can lose money if they do not pay.'**
  String messageLentLate(String amount, String until);

  /// No description provided for @messageLentCaughtUp.
  ///
  /// In en, this message translates to:
  /// **'The borrower has paid what was late for the loan you lent {amount} for.'**
  String messageLentCaughtUp(String amount);

  /// No description provided for @messageLentDefaulted.
  ///
  /// In en, this message translates to:
  /// **'The loan you lent {amount} for is more than {days} days late. {left} of your money is still out, and you may lose it.'**
  String messageLentDefaulted(String amount, String days, String left);

  /// No description provided for @messageLentWrittenOff.
  ///
  /// In en, this message translates to:
  /// **'The loan you lent {amount} for was written off. You have lost {lost}. If the borrower still pays, you get your part.'**
  String messageLentWrittenOff(String amount, String lost);

  /// No description provided for @messageLentRecovered.
  ///
  /// In en, this message translates to:
  /// **'{amount} from the loan that was written off is in your bank account: {principal} of the money you lent and {interest} interest.'**
  String messageLentRecovered(String amount, String principal, String interest);

  /// No description provided for @errorAmountChanged.
  ///
  /// In en, this message translates to:
  /// **'The amount has changed. Look at what it costs now.'**
  String get errorAmountChanged;

  /// No description provided for @errorPayoffNotYet.
  ///
  /// In en, this message translates to:
  /// **'You paid an instalment before its day. You can pay everything back from that day on.'**
  String get errorPayoffNotYet;

  /// No description provided for @errorBooksNotReady.
  ///
  /// In en, this message translates to:
  /// **'Your last payment is still being booked. Try again in a moment.'**
  String get errorBooksNotReady;

  /// No description provided for @homeHelp.
  ///
  /// In en, this message translates to:
  /// **'Help and facts'**
  String get homeHelp;

  /// No description provided for @complaintsTitle.
  ///
  /// In en, this message translates to:
  /// **'Complaints'**
  String get complaintsTitle;

  /// No description provided for @complaintsHelp.
  ///
  /// In en, this message translates to:
  /// **'Tell us what went wrong. A person answers.'**
  String get complaintsHelp;

  /// No description provided for @complaintNew.
  ///
  /// In en, this message translates to:
  /// **'Send a complaint'**
  String get complaintNew;

  /// No description provided for @complaintNewHelp.
  ///
  /// In en, this message translates to:
  /// **'Our team reads it and answers in the app.'**
  String get complaintNewHelp;

  /// No description provided for @noComplaints.
  ///
  /// In en, this message translates to:
  /// **'You have not sent a complaint.'**
  String get noComplaints;

  /// No description provided for @complaintTopic.
  ///
  /// In en, this message translates to:
  /// **'What is it about?'**
  String get complaintTopic;

  /// No description provided for @complaintText.
  ///
  /// In en, this message translates to:
  /// **'What went wrong?'**
  String get complaintText;

  /// No description provided for @complaintTextHelp.
  ///
  /// In en, this message translates to:
  /// **'Never write your password or a code from an SMS.'**
  String get complaintTextHelp;

  /// No description provided for @complaintSend.
  ///
  /// In en, this message translates to:
  /// **'Send'**
  String get complaintSend;

  /// No description provided for @complaintOpen.
  ///
  /// In en, this message translates to:
  /// **'Waiting for an answer'**
  String get complaintOpen;

  /// No description provided for @complaintAnswered.
  ///
  /// In en, this message translates to:
  /// **'Answered'**
  String get complaintAnswered;

  /// No description provided for @complaintSentOn.
  ///
  /// In en, this message translates to:
  /// **'Sent on {date}'**
  String complaintSentOn(String date);

  /// No description provided for @complaintDue.
  ///
  /// In en, this message translates to:
  /// **'Our team answers by {date}. You get a message then.'**
  String complaintDue(String date);

  /// No description provided for @complaintAnswer.
  ///
  /// In en, this message translates to:
  /// **'Our answer'**
  String get complaintAnswer;

  /// No description provided for @complaintYours.
  ///
  /// In en, this message translates to:
  /// **'What you wrote'**
  String get complaintYours;

  /// No description provided for @topicPayment.
  ///
  /// In en, this message translates to:
  /// **'A payment'**
  String get topicPayment;

  /// No description provided for @topicLoan.
  ///
  /// In en, this message translates to:
  /// **'A loan or a request'**
  String get topicLoan;

  /// No description provided for @topicAccount.
  ///
  /// In en, this message translates to:
  /// **'My account or ID check'**
  String get topicAccount;

  /// No description provided for @topicStaff.
  ///
  /// In en, this message translates to:
  /// **'How I was treated'**
  String get topicStaff;

  /// No description provided for @topicOther.
  ///
  /// In en, this message translates to:
  /// **'Something else'**
  String get topicOther;

  /// No description provided for @messageComplaintAnswered.
  ///
  /// In en, this message translates to:
  /// **'We have answered the complaint you sent on {until}.'**
  String messageComplaintAnswered(String until);

  /// No description provided for @figuresTitle.
  ///
  /// In en, this message translates to:
  /// **'How our loans are doing'**
  String get figuresTitle;

  /// No description provided for @figuresLinkHelp.
  ///
  /// In en, this message translates to:
  /// **'Late loans and losses, for everyone to see'**
  String get figuresLinkHelp;

  /// No description provided for @figuresAsOf.
  ///
  /// In en, this message translates to:
  /// **'All loans on this platform together, on {date}. No names.'**
  String figuresAsOf(String date);

  /// No description provided for @figuresRisk.
  ///
  /// In en, this message translates to:
  /// **'Lenders can lose money. What happened so far does not tell what comes next.'**
  String get figuresRisk;

  /// No description provided for @figuresNoLoans.
  ///
  /// In en, this message translates to:
  /// **'No loan was paid out yet.'**
  String get figuresNoLoans;

  /// No description provided for @figuresLate.
  ///
  /// In en, this message translates to:
  /// **'Late loans'**
  String get figuresLate;

  /// No description provided for @figuresRunning.
  ///
  /// In en, this message translates to:
  /// **'Running loans'**
  String get figuresRunning;

  /// No description provided for @figuresStillOut.
  ///
  /// In en, this message translates to:
  /// **'Money not back yet'**
  String get figuresStillOut;

  /// No description provided for @figuresLateLoans.
  ///
  /// In en, this message translates to:
  /// **'Loans that are late'**
  String get figuresLateLoans;

  /// No description provided for @figuresLateMoney.
  ///
  /// In en, this message translates to:
  /// **'Money in late loans'**
  String get figuresLateMoney;

  /// No description provided for @figuresVeryLate.
  ///
  /// In en, this message translates to:
  /// **'More than {days} days late'**
  String figuresVeryLate(int days);

  /// No description provided for @figuresLosses.
  ///
  /// In en, this message translates to:
  /// **'Losses'**
  String get figuresLosses;

  /// No description provided for @figuresLent.
  ///
  /// In en, this message translates to:
  /// **'All money lent so far'**
  String get figuresLent;

  /// No description provided for @figuresWrittenOff.
  ///
  /// In en, this message translates to:
  /// **'Loans written off'**
  String get figuresWrittenOff;

  /// No description provided for @figuresLost.
  ///
  /// In en, this message translates to:
  /// **'Money lost'**
  String get figuresLost;

  /// No description provided for @figuresHelp.
  ///
  /// In en, this message translates to:
  /// **'Without interest. The part of money in late loans is of the money not back yet. The part lost is of all money lent so far.'**
  String get figuresHelp;

  /// No description provided for @figuresMonths.
  ///
  /// In en, this message translates to:
  /// **'Month by month'**
  String get figuresMonths;

  /// No description provided for @figuresMonthLate.
  ///
  /// In en, this message translates to:
  /// **'In late loans: {part}'**
  String figuresMonthLate(String part);

  /// No description provided for @figuresMonthLost.
  ///
  /// In en, this message translates to:
  /// **'Lost so far: {part}'**
  String figuresMonthLost(String part);

  /// No description provided for @bankAccountTitle.
  ///
  /// In en, this message translates to:
  /// **'My bank account'**
  String get bankAccountTitle;

  /// No description provided for @bankAccountHelp.
  ///
  /// In en, this message translates to:
  /// **'Your payments come from this account, and money for you goes to it.'**
  String get bankAccountHelp;

  /// No description provided for @bankAccountFirst.
  ///
  /// In en, this message translates to:
  /// **'Add your bank account first. Your payments come from it, and money for you goes to it.'**
  String get bankAccountFirst;

  /// No description provided for @bankLabel.
  ///
  /// In en, this message translates to:
  /// **'Bank'**
  String get bankLabel;

  /// No description provided for @accountNumber.
  ///
  /// In en, this message translates to:
  /// **'Account number'**
  String get accountNumber;

  /// No description provided for @accountHolder.
  ///
  /// In en, this message translates to:
  /// **'Account holder'**
  String get accountHolder;

  /// No description provided for @accountHolderHelp.
  ///
  /// In en, this message translates to:
  /// **'This is the name on your ID. You can only use an account in your own name.'**
  String get accountHolderHelp;

  /// No description provided for @bankAccountConsent.
  ///
  /// In en, this message translates to:
  /// **'I agree that the bank checks whether this account is mine.'**
  String get bankAccountConsent;

  /// No description provided for @saveAndContinue.
  ///
  /// In en, this message translates to:
  /// **'Save and continue'**
  String get saveAndContinue;

  /// No description provided for @saveBankAccount.
  ///
  /// In en, this message translates to:
  /// **'Save account'**
  String get saveBankAccount;

  /// No description provided for @changeBankAccount.
  ///
  /// In en, this message translates to:
  /// **'Use another account'**
  String get changeBankAccount;

  /// No description provided for @keepBankAccount.
  ///
  /// In en, this message translates to:
  /// **'Keep the old account'**
  String get keepBankAccount;

  /// No description provided for @errorAccountNumber.
  ///
  /// In en, this message translates to:
  /// **'Enter 8 to 20 digits.'**
  String get errorAccountNumber;

  /// No description provided for @errorAccountNeeded.
  ///
  /// In en, this message translates to:
  /// **'Add your bank account first.'**
  String get errorAccountNeeded;

  /// No description provided for @errorAccountNotYours.
  ///
  /// In en, this message translates to:
  /// **'The bank says that this account is not in your name. Check the bank and the number.'**
  String get errorAccountNotYours;

  /// No description provided for @errorAccountInUse.
  ///
  /// In en, this message translates to:
  /// **'A transfer of yours is under way. Try again when it has arrived.'**
  String get errorAccountInUse;

  /// No description provided for @accountEnding.
  ///
  /// In en, this message translates to:
  /// **'Ending {ending}'**
  String accountEnding(String ending);

  /// No description provided for @payFrom.
  ///
  /// In en, this message translates to:
  /// **'From: {bank}, ending {ending}'**
  String payFrom(String bank, String ending);

  /// No description provided for @myLimitTitle.
  ///
  /// In en, this message translates to:
  /// **'Your borrowing limit'**
  String get myLimitTitle;

  /// No description provided for @myLimitHelp.
  ///
  /// In en, this message translates to:
  /// **'See your credit score and how much you can borrow, before you ask for a loan.'**
  String get myLimitHelp;

  /// No description provided for @myLimitCheck.
  ///
  /// In en, this message translates to:
  /// **'Check my limit'**
  String get myLimitCheck;

  /// No description provided for @myLimitCheckHelp.
  ///
  /// In en, this message translates to:
  /// **'We look at your credit history, income and bank account. This is not a loan request, and lenders do not see it.'**
  String get myLimitCheckHelp;

  /// No description provided for @myLimitConsent.
  ///
  /// In en, this message translates to:
  /// **'I agree that my credit history, income and bank account are checked to work out my limit.'**
  String get myLimitConsent;

  /// No description provided for @myLimitRange.
  ///
  /// In en, this message translates to:
  /// **'{min} to {max}'**
  String myLimitRange(String min, String max);

  /// No description provided for @myLimitEstimate.
  ///
  /// In en, this message translates to:
  /// **'An estimate for {months} months, not a promise. The amount and the length can change the answer, and a larger loan can lower your grade.'**
  String myLimitEstimate(int months);

  /// No description provided for @myLimitTeam.
  ///
  /// In en, this message translates to:
  /// **'Our team looks at your request before you get an answer.'**
  String get myLimitTeam;

  /// No description provided for @myLimitNotNow.
  ///
  /// In en, this message translates to:
  /// **'You cannot borrow right now.'**
  String get myLimitNotNow;

  /// No description provided for @myLimitTips.
  ///
  /// In en, this message translates to:
  /// **'What can help: pay loans and bills on time, and pay back other loans first.'**
  String get myLimitTips;

  /// No description provided for @myLimitScoreOf.
  ///
  /// In en, this message translates to:
  /// **'{score} of {best}'**
  String myLimitScoreOf(int score, int best);

  /// No description provided for @myLimitScoreNeeded.
  ///
  /// In en, this message translates to:
  /// **'Score needed today'**
  String get myLimitScoreNeeded;

  /// No description provided for @myLimitRoom.
  ///
  /// In en, this message translates to:
  /// **'Monthly payment you can carry'**
  String get myLimitRoom;

  /// No description provided for @myLimitHelps.
  ///
  /// In en, this message translates to:
  /// **'What helps you: {parts}'**
  String myLimitHelps(String parts);

  /// No description provided for @myLimitBetter.
  ///
  /// In en, this message translates to:
  /// **'Can be better: {parts}'**
  String myLimitBetter(String parts);

  /// No description provided for @myLimitDates.
  ///
  /// In en, this message translates to:
  /// **'Checked on {checked}. Valid until {until}.'**
  String myLimitDates(String checked, String until);

  /// No description provided for @myLimitPrivate.
  ///
  /// In en, this message translates to:
  /// **'Only you see your score. Lenders see your grade.'**
  String get myLimitPrivate;

  /// No description provided for @myLimitAsk.
  ///
  /// In en, this message translates to:
  /// **'Ask for a loan'**
  String get myLimitAsk;

  /// No description provided for @myLimitAgain.
  ///
  /// In en, this message translates to:
  /// **'Check again'**
  String get myLimitAgain;

  /// No description provided for @greetMorning.
  ///
  /// In en, this message translates to:
  /// **'Good morning, {name}'**
  String greetMorning(String name);

  /// No description provided for @greetAfternoon.
  ///
  /// In en, this message translates to:
  /// **'Good afternoon, {name}'**
  String greetAfternoon(String name);

  /// No description provided for @greetEvening.
  ///
  /// In en, this message translates to:
  /// **'Good evening, {name}'**
  String greetEvening(String name);

  /// No description provided for @navHome.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get navHome;

  /// No description provided for @navLoans.
  ///
  /// In en, this message translates to:
  /// **'Loans'**
  String get navLoans;

  /// No description provided for @navEarnings.
  ///
  /// In en, this message translates to:
  /// **'Earnings'**
  String get navEarnings;

  /// No description provided for @navRequests.
  ///
  /// In en, this message translates to:
  /// **'Requests'**
  String get navRequests;

  /// No description provided for @navProfile.
  ///
  /// In en, this message translates to:
  /// **'Profile'**
  String get navProfile;

  /// No description provided for @navNew.
  ///
  /// In en, this message translates to:
  /// **'Borrow or lend'**
  String get navNew;

  /// No description provided for @modeBorrow.
  ///
  /// In en, this message translates to:
  /// **'Borrowing'**
  String get modeBorrow;

  /// No description provided for @modeLend.
  ///
  /// In en, this message translates to:
  /// **'Lending'**
  String get modeLend;

  /// No description provided for @leftToPay.
  ///
  /// In en, this message translates to:
  /// **'Left to pay'**
  String get leftToPay;

  /// No description provided for @paidBackPercent.
  ///
  /// In en, this message translates to:
  /// **'{percent}% paid back'**
  String paidBackPercent(int percent);

  /// No description provided for @payNowShort.
  ///
  /// In en, this message translates to:
  /// **'Pay now'**
  String get payNowShort;

  /// No description provided for @hideAmounts.
  ///
  /// In en, this message translates to:
  /// **'Hide amounts'**
  String get hideAmounts;

  /// No description provided for @showAmounts.
  ///
  /// In en, this message translates to:
  /// **'Show amounts'**
  String get showAmounts;

  /// No description provided for @startBorrowTitle.
  ///
  /// In en, this message translates to:
  /// **'Start your first loan'**
  String get startBorrowTitle;

  /// No description provided for @startBorrowHelp.
  ///
  /// In en, this message translates to:
  /// **'Borrow from people in Nepal. You see every cost before you send anything.'**
  String get startBorrowHelp;

  /// No description provided for @allPaidTitle.
  ///
  /// In en, this message translates to:
  /// **'Everything is paid back'**
  String get allPaidTitle;

  /// No description provided for @allPaidHelp.
  ///
  /// In en, this message translates to:
  /// **'You owe nothing now.'**
  String get allPaidHelp;

  /// No description provided for @startLendTitle.
  ///
  /// In en, this message translates to:
  /// **'Start lending small amounts'**
  String get startLendTitle;

  /// No description provided for @startLendHelp.
  ///
  /// In en, this message translates to:
  /// **'You choose who gets your money. You can lose what you lend.'**
  String get startLendHelp;

  /// No description provided for @youHaveLent.
  ///
  /// In en, this message translates to:
  /// **'You have lent'**
  String get youHaveLent;

  /// No description provided for @dueInDays.
  ///
  /// In en, this message translates to:
  /// **'{days, plural, =0{Due today} =1{Due tomorrow} other{Due in {days} days}}'**
  String dueInDays(int days);

  /// No description provided for @expectedInDays.
  ///
  /// In en, this message translates to:
  /// **'{days, plural, =0{Expected today} =1{Expected tomorrow} other{Expected in {days} days}}'**
  String expectedInDays(int days);

  /// No description provided for @nextToCome.
  ///
  /// In en, this message translates to:
  /// **'Next payment to you'**
  String get nextToCome;

  /// No description provided for @runningLoans.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{Running loan} other{Running loans}}'**
  String runningLoans(int count);

  /// No description provided for @lastPayment.
  ///
  /// In en, this message translates to:
  /// **'Last payment'**
  String get lastPayment;

  /// No description provided for @seeAll.
  ///
  /// In en, this message translates to:
  /// **'See all'**
  String get seeAll;

  /// No description provided for @instalmentsPaid.
  ///
  /// In en, this message translates to:
  /// **'{paid} of {total} instalments paid'**
  String instalmentsPaid(int paid, int total);

  /// No description provided for @limitUpTo.
  ///
  /// In en, this message translates to:
  /// **'You may be able to borrow up to {amount}'**
  String limitUpTo(String amount);

  /// No description provided for @limitNote.
  ///
  /// In en, this message translates to:
  /// **'An estimate, not a promise.'**
  String get limitNote;

  /// No description provided for @seeDetails.
  ///
  /// In en, this message translates to:
  /// **'See details'**
  String get seeDetails;

  /// No description provided for @interestReceived.
  ///
  /// In en, this message translates to:
  /// **'Interest received'**
  String get interestReceived;

  /// No description provided for @lookTitle.
  ///
  /// In en, this message translates to:
  /// **'Look'**
  String get lookTitle;

  /// No description provided for @lookDanphe.
  ///
  /// In en, this message translates to:
  /// **'Danphe'**
  String get lookDanphe;

  /// No description provided for @lookDanpheHelp.
  ///
  /// In en, this message translates to:
  /// **'Green and copper, with the Dhaka pattern'**
  String get lookDanpheHelp;

  /// No description provided for @lookBlue.
  ///
  /// In en, this message translates to:
  /// **'Blue'**
  String get lookBlue;

  /// No description provided for @lookBlueHelp.
  ///
  /// In en, this message translates to:
  /// **'Navy and blue, clean and bright'**
  String get lookBlueHelp;

  /// No description provided for @signInHelp.
  ///
  /// In en, this message translates to:
  /// **'Sign up or sign in with your mobile number. We send you a 6-digit code.'**
  String get signInHelp;

  /// No description provided for @faceTitle.
  ///
  /// In en, this message translates to:
  /// **'Face check'**
  String get faceTitle;

  /// No description provided for @faceInside.
  ///
  /// In en, this message translates to:
  /// **'Keep your face inside the outline.'**
  String get faceInside;

  /// No description provided for @faceHold.
  ///
  /// In en, this message translates to:
  /// **'Hold still for the photo'**
  String get faceHold;

  /// No description provided for @faceSteps.
  ///
  /// In en, this message translates to:
  /// **'What to do'**
  String get faceSteps;

  /// No description provided for @closeScan.
  ///
  /// In en, this message translates to:
  /// **'Stop the scan'**
  String get closeScan;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'ne'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'ne':
      return AppLocalizationsNe();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
