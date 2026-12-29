// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get continueButton => 'Continue';

  @override
  String get saveButton => 'Confirm and save';

  @override
  String get skipButton => 'Skip for now';

  @override
  String get retryButton => 'Try again';

  @override
  String get editButton => 'Edit';

  @override
  String get closeButton => 'Close';

  @override
  String get changeLanguage => 'Change language';

  @override
  String get optional => 'optional';

  @override
  String get phoneTitle => 'Enter your mobile number';

  @override
  String get phoneLabel => 'Mobile number';

  @override
  String get termsAgree => 'I agree to the terms and conditions';

  @override
  String get termsRead => 'Read the terms and conditions';

  @override
  String get termsTitle => 'Terms and conditions';

  @override
  String get termsBody =>
      'Draft: the final terms and conditions will appear here.';

  @override
  String get otpTitle => 'Enter the code';

  @override
  String get otpLabel => '6-digit code';

  @override
  String get otpResend => 'Send a new code';

  @override
  String get stepPersonal => 'Personal details';

  @override
  String get stepNidUpload => 'National ID card';

  @override
  String get stepNidConfirm => 'Confirm National ID details';

  @override
  String get stepFace => 'Face scan';

  @override
  String get stepIncome => 'Work and income';

  @override
  String get stepTds => 'Last year\'s TDS';

  @override
  String get stepReview => 'Review and submit';

  @override
  String get stepBiometric => 'Fingerprint unlock';

  @override
  String get firstName => 'First name';

  @override
  String get middleName => 'Middle name';

  @override
  String get lastName => 'Last name';

  @override
  String get dateOfBirth => 'Date of birth (AD)';

  @override
  String get gender => 'Gender';

  @override
  String get genderMale => 'Male';

  @override
  String get genderFemale => 'Female';

  @override
  String get genderOther => 'Other';

  @override
  String get email => 'Email';

  @override
  String get province => 'Province';

  @override
  String get provinceKoshi => 'Koshi';

  @override
  String get provinceMadhesh => 'Madhesh';

  @override
  String get provinceBagmati => 'Bagmati';

  @override
  String get provinceGandaki => 'Gandaki';

  @override
  String get provinceLumbini => 'Lumbini';

  @override
  String get provinceKarnali => 'Karnali';

  @override
  String get provinceSudurpashchim => 'Sudurpashchim';

  @override
  String get district => 'District';

  @override
  String get municipality => 'Municipality';

  @override
  String get ward => 'Ward number';

  @override
  String get nidUploadHelp =>
      'Add a clear photo of the front of your card. We will read the details for you.';

  @override
  String get nidFront => 'Front of card';

  @override
  String get takePhoto => 'Camera';

  @override
  String get chooseFromGallery => 'Gallery';

  @override
  String get uploadAgain => 'Upload a different photo';

  @override
  String get checkExtracted =>
      'We filled this in from your photo. Check it and correct any mistakes.';

  @override
  String get nidConsent =>
      'I agree that these details are compared with the National ID register, to confirm who I am';

  @override
  String get nidNumber => 'National ID number';

  @override
  String get fullName => 'Full name (English)';

  @override
  String get fullNameNe => 'Full name (Nepali)';

  @override
  String get citizenshipNumber => 'Citizenship number';

  @override
  String get permanentAddress => 'Permanent address';

  @override
  String get fatherName => 'Father\'s name';

  @override
  String get motherName => 'Mother\'s name';

  @override
  String get faceHelp =>
      'Hold the phone at eye level in good light, then follow the instructions.';

  @override
  String get faceStart => 'Start scan';

  @override
  String get faceLook => 'Look straight at the camera';

  @override
  String get faceBlink => 'Blink your eyes';

  @override
  String get faceTurn => 'Turn your head slowly to each side';

  @override
  String get faceChecking => 'Checking…';

  @override
  String get faceCameraError =>
      'The camera could not be opened. Allow camera access in your phone\'s settings and try again.';

  @override
  String get incomeSource => 'How do you earn money?';

  @override
  String get sourceSalary => 'Salary';

  @override
  String get sourceBusiness => 'Business';

  @override
  String get sourceSelfEmployed => 'Self-employed';

  @override
  String get sourceAgriculture => 'Agriculture';

  @override
  String get sourceRemittance => 'Remittance';

  @override
  String get sourceOther => 'Other';

  @override
  String get organization => 'Organization or business name';

  @override
  String get designation => 'Designation';

  @override
  String get employmentType => 'Job type';

  @override
  String get employmentPermanent => 'Permanent';

  @override
  String get employmentContract => 'Contract';

  @override
  String get employmentPartTime => 'Part-time';

  @override
  String get yearsOfService => 'Years of service';

  @override
  String get monthlyIncome => 'Monthly income (NPR)';

  @override
  String get otherIncome => 'Other monthly income (NPR)';

  @override
  String get pan => 'PAN number';

  @override
  String get tdsHelp =>
      'Add a photo of last year\'s TDS certificate. You can skip this step.';

  @override
  String get tdsCertificate => 'TDS certificate';

  @override
  String get fiscalYear => 'Fiscal year (BS), e.g. 2082/83';

  @override
  String get employer => 'Employer';

  @override
  String get grossIncome => 'Gross income (NPR)';

  @override
  String get taxDeducted => 'Tax deducted (NPR)';

  @override
  String get reviewHelp =>
      'Check each step before you submit. You cannot edit after submitting.';

  @override
  String get skipped => 'Skipped';

  @override
  String get declaration => 'I confirm that these details are true and correct';

  @override
  String get submitButton => 'Submit';

  @override
  String get biometricHelp =>
      'Unlock the app with your fingerprint. It never leaves your phone.';

  @override
  String get biometricEnable => 'Turn on fingerprint';

  @override
  String get biometricUnavailable =>
      'No fingerprint is set up on this phone. Add one in your phone\'s settings, or skip this step.';

  @override
  String get biometricReason => 'Scan your fingerprint to continue';

  @override
  String get biometricFailed => 'Your fingerprint was not recognized.';

  @override
  String get unlockTitle => 'App locked';

  @override
  String get unlockButton => 'Unlock';

  @override
  String get usePhoneInstead => 'Sign in with mobile number';

  @override
  String get statusSubmittedTitle => 'Application submitted';

  @override
  String get statusSubmittedBody => 'We are reviewing your details.';

  @override
  String get statusRejectedTitle => 'Application not approved';

  @override
  String get signOut => 'Sign out';

  @override
  String get fieldRequired => 'This field is required.';

  @override
  String get fieldInvalid => 'Check this value.';

  @override
  String get errorGeneric => 'Something went wrong. Try again.';

  @override
  String get errorInput =>
      'Some details are not valid. Check them and try again.';

  @override
  String get errorNetwork =>
      'Could not connect. Check your internet and try again.';

  @override
  String get errorPhone => 'Enter a 10-digit number starting with 97 or 98.';

  @override
  String get errorOtpTooSoon => 'Wait a minute before requesting another code.';

  @override
  String get errorOtpInvalid => 'The code is not correct.';

  @override
  String get errorOtpExpired => 'This code has expired. Request a new one.';

  @override
  String get errorOtpLocked => 'Too many wrong attempts. Request a new code.';

  @override
  String get errorUnderAge => 'You must be at least 18 years old.';

  @override
  String get errorPan => 'PAN must be 9 digits.';

  @override
  String get errorTax => 'Tax deducted cannot exceed gross income.';

  @override
  String get errorImageSize => 'The photo must be 5 MB or smaller.';

  @override
  String get errorImageType => 'Use a JPEG or PNG photo.';

  @override
  String get errorPhotoAccess =>
      'Could not open the camera or gallery. Check the app\'s permissions, or try the other option.';

  @override
  String get errorFace => 'We could not verify your face. Try again.';

  @override
  String get errorUnavailable =>
      'This service does not answer right now. Try again later.';

  @override
  String get errorNidMismatch =>
      'The name or birth date does not match the National ID register. Correct them to be the same as on your card.';

  @override
  String get errorNidNotFound =>
      'This National ID number is not in the register. Check the number on your card.';

  @override
  String get errorNidUsed =>
      'Another account already uses this National ID. If it is yours, sign in with the mobile number you used before.';

  @override
  String get errorConsent => 'Agree to the National ID check to continue.';

  @override
  String get backButton => 'Back';

  @override
  String get nidPhotoSaved =>
      'Your card photo is already saved. Add another only if you want to replace it.';

  @override
  String get faceAlreadyVerified => 'Your face is already verified.';

  @override
  String get faceKeep => 'Continue without a new scan';

  @override
  String get photoHint => 'Place the whole card in the frame and avoid glare.';

  @override
  String get photoAdded => 'Photo added';

  @override
  String get leaveTitle => 'Use a different mobile number?';

  @override
  String get leaveBody =>
      'You will be signed out. Your saved details are kept for this number.';

  @override
  String get leaveConfirm => 'Sign out';

  @override
  String get leaveCancel => 'Stay';

  @override
  String get sectionName => 'About you';

  @override
  String get sectionAddress => 'Contact and address';

  @override
  String get sectionCard => 'Card details';

  @override
  String get sectionFamily => 'Address and family';

  @override
  String get sectionWork => 'Work';

  @override
  String get sectionIncome => 'Income';

  @override
  String stepProgress(int current, int total) {
    return 'Step $current of $total';
  }

  @override
  String otpHelp(String phone) {
    return 'Enter the code sent to $phone.';
  }

  @override
  String otpResendIn(int seconds) {
    return 'Send a new code in ${seconds}s';
  }

  @override
  String get loginTitle => 'Log in';

  @override
  String get loginHelp =>
      'For approved accounts. Use your mobile number and password.';

  @override
  String loginSavedHelp(String phone) {
    return 'Welcome back. Log in to $phone.';
  }

  @override
  String get loginButton => 'Log in';

  @override
  String get loginLink => 'Already approved? Log in with password';

  @override
  String get registerLink =>
      'New here, or waiting for approval? Use an SMS code';

  @override
  String get loginFingerprint => 'Log in with fingerprint';

  @override
  String get useAnotherNumber => 'Use another number';

  @override
  String get password => 'Password';

  @override
  String get newPassword => 'New password';

  @override
  String get currentPassword => 'Current password';

  @override
  String get confirmPassword => 'Type the new password again';

  @override
  String get passwordRule =>
      'At least 8 characters, with letters. Avoid common passwords.';

  @override
  String get showPassword => 'Show password';

  @override
  String get hidePassword => 'Hide password';

  @override
  String get forgotPassword => 'Forgot password?';

  @override
  String get forgotTitle => 'Reset your password';

  @override
  String get forgotHelp => 'We will send a 6-digit code to your mobile number.';

  @override
  String forgotCodeHelp(String phone) {
    return 'If $phone has an approved account, we sent it a code. Enter it with a new password.';
  }

  @override
  String get sendCode => 'Send code';

  @override
  String get resetButton => 'Save and log in';

  @override
  String get createPasswordTitle => 'Create a password';

  @override
  String get createPasswordHelp =>
      'Your account is approved. Create a password to log in from now on.';

  @override
  String get changePasswordTitle => 'Change password';

  @override
  String get passwordSaved => 'Password saved.';

  @override
  String get savePassword => 'Save password';

  @override
  String get homeVerified => 'Verified account';

  @override
  String get homeDetails => 'Your details';

  @override
  String get homeSecurity => 'Security';

  @override
  String get fingerprintLogin => 'Log in with fingerprint';

  @override
  String get fingerprintLoginHelp => 'Your password always works too.';

  @override
  String get logOut => 'Log out';

  @override
  String get checkStatus => 'Check again';

  @override
  String rejectionReason(String reason) {
    return 'Reason: $reason';
  }

  @override
  String get fixDetails => 'Correct my details';

  @override
  String get errorLogin => 'The mobile number or password is not correct.';

  @override
  String get errorLoginLocked =>
      'Too many wrong attempts. Try again in 15 minutes.';

  @override
  String get errorPasswordWeak =>
      'This password is too easy to guess. Use at least 8 characters, with letters.';

  @override
  String get errorPasswordWrong => 'Your current password is not correct.';

  @override
  String get errorPasswordMatch => 'The passwords do not match.';

  @override
  String get errorNotApproved => 'Your application has not been approved yet.';

  @override
  String get fingerprintMissing =>
      'No fingerprint is set up on this phone. Add one in your phone\'s settings first.';

  @override
  String get readyTitle => 'Keep these ready';

  @override
  String get photoPrivacy => 'Only our review team can see your photos.';

  @override
  String get timelineSent => 'Details sent';

  @override
  String get timelineReview => 'Our team checks your details';

  @override
  String get timelineOpen => 'Create a password and log in';

  @override
  String get errorTitle => 'We could not load your account';

  @override
  String get errorStaff =>
      'Staff accounts cannot use the app. Use the web portal.';

  @override
  String get demoLabel => 'Demo';

  @override
  String get scenarioCapLifted => 'Scenario: cap lifted (not legal today)';

  @override
  String get borrowTitle => 'Borrow';

  @override
  String get borrowTileHelp => 'Ask for a loan and see the cost first';

  @override
  String get lendTitle => 'Lend';

  @override
  String get lendTileHelp => 'Say how much you want to lend';

  @override
  String get myRequests => 'My requests';

  @override
  String get myRequestsHelp => 'See where each one is';

  @override
  String get noRequests => 'You have no requests yet.';

  @override
  String get borrowRequestName => 'Borrow request';

  @override
  String get lendRequestName => 'Lend request';

  @override
  String get borrowHelp =>
      'Tell us what you need. You see the cost before you send anything.';

  @override
  String get amountLabel => 'Amount (NPR)';

  @override
  String amountRange(String min, String max) {
    return 'Between $min and $max';
  }

  @override
  String get monthsLabel => 'Length in months';

  @override
  String get purposeLabel => 'What is the loan for?';

  @override
  String get purposeHelp => 'Lenders will see this.';

  @override
  String get purposeHome => 'Home repair';

  @override
  String get purposeShop => 'Shop stock';

  @override
  String get purposeBusiness => 'Business';

  @override
  String get purposeEducation => 'Education';

  @override
  String get purposeMedical => 'Medical treatment';

  @override
  String get purposeFarming => 'Farming';

  @override
  String get purposeVehicle => 'Vehicle';

  @override
  String get purposeHousehold => 'Household goods';

  @override
  String get purposeFamily => 'Family event';

  @override
  String get purposeOther => 'Other';

  @override
  String get borrowConsent =>
      'I agree that my credit history, income and bank account are checked for this request.';

  @override
  String get seeCost => 'See what it costs';

  @override
  String get noRoomToBorrow => 'You cannot borrow more at the moment.';

  @override
  String get seeMyRequests => 'See my requests';

  @override
  String get previewTitle => 'What it costs';

  @override
  String get previewHelp => 'Nothing has been sent yet.';

  @override
  String get loanAmount => 'Loan amount';

  @override
  String get loanLength => 'Length';

  @override
  String monthsCount(int count) {
    return '$count months';
  }

  @override
  String get monthlyPayment => 'Monthly payment';

  @override
  String get totalInterest => 'Total interest';

  @override
  String get yearlyRate => 'Yearly interest';

  @override
  String get platformFee => 'Platform fee';

  @override
  String get rateNote =>
      'This is the highest rate today. After the check, your rate is the same or lower.';

  @override
  String get feeNote =>
      'The fee is paid separately. It is never taken from the loan.';

  @override
  String get sendRequest => 'Send request';

  @override
  String get changeRequest => 'Change it';

  @override
  String get lendHelp => 'Make a plan for how much you want to lend.';

  @override
  String get lendNoMoney =>
      'No money moves now. This is only a plan, and you confirm every loan yourself.';

  @override
  String get lendRisk =>
      'If a borrower does not pay back, you can lose your money.';

  @override
  String lendAmountHelp(String min, String max) {
    return 'At least $min. You can offer up to $max.';
  }

  @override
  String get lowestGrade => 'Lowest grade you accept';

  @override
  String get gradeA => 'Only A: very strong';

  @override
  String get gradeB => 'B or better: good';

  @override
  String get gradeC => 'C or better: checked by our team';

  @override
  String get gradeNew => 'Everyone, also without credit history';

  @override
  String get longestLoan => 'Longest loan you accept, in months';

  @override
  String get lendConsent =>
      'I agree that the name on my bank account is checked for this request.';

  @override
  String get gradeLabel => 'Grade';

  @override
  String get askedOn => 'Asked on';

  @override
  String get openUntil => 'Open until';

  @override
  String get reasonsTitle => 'Reasons';

  @override
  String canBorrowUpTo(String amount) {
    return 'You can borrow up to $amount.';
  }

  @override
  String get cancelRequest => 'Cancel request';

  @override
  String get cancelTitle => 'Cancel this request?';

  @override
  String get cancelBody =>
      'This cannot be undone. You can make a new request later.';

  @override
  String get keepRequest => 'Keep it';

  @override
  String get statusUnfinished => 'Not finished';

  @override
  String get statusUnfinishedHelp =>
      'One of our checks did not answer, so nothing is decided. Try again in a moment.';

  @override
  String get statusInReview => 'Being checked';

  @override
  String get statusInReviewTitle => 'Our team is checking your request';

  @override
  String get statusInReviewHelp => 'You will see the answer here.';

  @override
  String get statusNeedsInfo => 'We have a question';

  @override
  String get statusNeedsInfoHelp => 'Our team needs something from you.';

  @override
  String get statusListed => 'Approved';

  @override
  String get statusListedHelp =>
      'Your request is approved. Next, lenders decide if they want to lend to you.';

  @override
  String get statusSigning => 'Ready to sign';

  @override
  String get statusSigningHelp =>
      'Lenders have promised the whole amount. Everyone signs the agreement now. No money has moved yet.';

  @override
  String get statusFunding => 'Collecting the money';

  @override
  String get statusFundingHelp =>
      'The lenders are sending their money. You are paid when all of it has arrived.';

  @override
  String get statusPaidOut => 'Paid out';

  @override
  String get statusPaidOutHelp => 'The money was sent to your bank account.';

  @override
  String get statusDeclined => 'Declined';

  @override
  String get statusDeclinedHelp =>
      'We cannot accept this request. The reasons are below.';

  @override
  String get statusCancelled => 'Cancelled';

  @override
  String get statusCancelledHelp => 'You cancelled this request.';

  @override
  String get statusExpired => 'Time is over';

  @override
  String get statusExpiredHelp =>
      'This request ended by itself. You can make a new one.';

  @override
  String get statusRefunded => 'Not paid out';

  @override
  String get statusRefundedHelp =>
      'The money did not come together, so there is no loan. Everyone gets their money back.';

  @override
  String get statusOpen => 'Open';

  @override
  String get statusOpenHelp =>
      'No money has moved. You confirm every loan yourself.';

  @override
  String get statusUsedUp => 'Fully pledged';

  @override
  String get statusUsedUpHelp => 'All of this amount is promised to borrowers.';

  @override
  String get reasonUnknown => 'We have no information for one of our checks.';

  @override
  String get reasonR01 => 'Your identity is not approved yet.';

  @override
  String reasonR02(String min, String max) {
    return 'Borrowers must be between $min and $max years old.';
  }

  @override
  String get reasonR03 => 'You are on the credit blacklist.';

  @override
  String get reasonR04 => 'Your credit score is below the level needed today.';

  @override
  String reasonR05(String days) {
    return 'You have a loan elsewhere that is more than $days days late.';
  }

  @override
  String get reasonR06 => 'This loan would take you over your borrowing limit.';

  @override
  String reasonR07(String min, String max) {
    return 'The loan must run between $min and $max months.';
  }

  @override
  String get reasonR08 => 'The interest rate is above the allowed maximum.';

  @override
  String reasonR09(String percent) {
    return 'All your instalments together would take more than $percent% of your income.';
  }

  @override
  String get reasonR10 => 'Your monthly income is below the minimum.';

  @override
  String get reasonR11 => 'You have a late loan on this platform.';

  @override
  String get reasonR12 =>
      'There is too little credit history to score you automatically.';

  @override
  String reasonR13(String percent) {
    return 'Your instalments would take more than $percent% of your income.';
  }

  @override
  String get reasonR14 =>
      'You applied for credit many times in the last 90 days.';

  @override
  String reasonR15(String count) {
    return 'You already have more than $count active loans.';
  }

  @override
  String get reasonR16 => 'We could not confirm your income automatically.';

  @override
  String get reasonBankName =>
      'The name on your bank account does not match your ID closely enough.';

  @override
  String get reasonPhone => 'This phone is linked to another account.';

  @override
  String get reasonPoints => 'Too few points in total.';

  @override
  String get reasonNoScore => 'There is no credit score.';

  @override
  String reasonAmount(String amount) {
    return 'Our team checks every request above NPR $amount.';
  }

  @override
  String get reasonAlways => 'Our team checks every request at the moment.';

  @override
  String get reasonL1 => 'Your account is not approved or is blocked.';

  @override
  String reasonL2(String amount) {
    return 'This would take you over the lending limit of NPR $amount.';
  }

  @override
  String reasonL3(String amount) {
    return 'For more than NPR $amount we ask where the money comes from.';
  }

  @override
  String get errorAmountLow => 'This amount is too small.';

  @override
  String get errorAmountHigh => 'This is more than you can ask for.';

  @override
  String get errorTerm => 'This number of months is not allowed.';

  @override
  String get errorTooManyRequests =>
      'You already have an open borrow request. Cancel it, or wait until it ends, before you ask again.';

  @override
  String get errorRole =>
      'Your account is not set up for this. Contact support.';

  @override
  String get errorRequestMoved =>
      'This request has changed. Open it again to see where it is.';

  @override
  String get messagesTitle => 'Messages';

  @override
  String get messagesHelp => 'News about your requests, pledges and loans';

  @override
  String get noMessages => 'You have no messages yet.';

  @override
  String get messageNew => 'New';

  @override
  String newMessages(int count) {
    return '$count new';
  }

  @override
  String messageBorrowApproved(String amount) {
    return 'Your borrow request of $amount is approved.';
  }

  @override
  String messageBorrowApprovedLess(String amount, String asked) {
    return 'Your borrow request is approved for $amount of $asked.';
  }

  @override
  String get messageBorrowQuestion =>
      'We have a question about your borrow request.';

  @override
  String messageBorrowDeclined(String amount) {
    return 'Your borrow request of $amount is declined.';
  }

  @override
  String messageLendApproved(String amount) {
    return 'Your lend request of $amount is open.';
  }

  @override
  String messageLendApprovedLess(String amount, String asked) {
    return 'Your lend request is open for $amount of $asked.';
  }

  @override
  String get messageLendQuestion =>
      'We have a question about your lend request.';

  @override
  String messageLendDeclined(String amount) {
    return 'Your lend request of $amount is declined.';
  }

  @override
  String get askedAmount => 'You asked for';

  @override
  String get questionTitle => 'Our question';

  @override
  String get answerLabel => 'Your answer';

  @override
  String get answerHelp =>
      'You can add up to 3 files, for example a payslip or bank statement. Photo or PDF, 5 MB each.';

  @override
  String get yourAnswer => 'Your answer';

  @override
  String get sendAnswer => 'Send answer';

  @override
  String get removeFile => 'Remove file';

  @override
  String fileNumber(int number) {
    return 'File $number';
  }

  @override
  String filesAdded(int count) {
    return 'Files added: $count';
  }

  @override
  String get errorFileSize => 'Each file must be 5 MB or smaller.';

  @override
  String get errorFileType => 'Use a PDF, or a JPEG or PNG photo.';

  @override
  String get errorTooManyFiles => 'Add at most 3 files.';

  @override
  String get errorFileAccess =>
      'Could not open this file. Check the app\'s permissions, or try another file.';

  @override
  String get cancelLendBody =>
      'This cannot be undone. Pledges you already made stay.';

  @override
  String get findLoans => 'Find loans';

  @override
  String get findLoansHelp => 'See who needs a loan, and choose yourself';

  @override
  String get myPledges => 'My pledges';

  @override
  String get myPledgesHelp => 'What you promised to lend';

  @override
  String get noPledges => 'You have no pledges yet.';

  @override
  String get filterTitle => 'Filter';

  @override
  String get filterGrade => 'Grade';

  @override
  String get filterAmount => 'Loan amount';

  @override
  String get filterMonths => 'Length';

  @override
  String get filterAny => 'All';

  @override
  String upToAmount(String amount) {
    return 'Up to $amount';
  }

  @override
  String upToMonths(int count) {
    return 'Up to $count months';
  }

  @override
  String get noLoans =>
      'No loan is open for lenders right now. Look again later, or change the filter.';

  @override
  String get needLendRequest =>
      'Make a lend request first. It says how much you want to lend and which loans you accept.';

  @override
  String get makeLendRequest => 'Make a lend request';

  @override
  String get suggestedLoans => 'Loans that fit';

  @override
  String get suggestedLoansHelp =>
      'Only suggestions. You decide about each one yourself.';

  @override
  String get noMatches => 'No open loan fits this request right now.';

  @override
  String stillNeeded(String amount) {
    return '$amount still needed';
  }

  @override
  String pledgedPart(String pledged, String amount) {
    return '$pledged of $amount promised';
  }

  @override
  String gradeName(String grade) {
    return 'Grade $grade';
  }

  @override
  String get gradeNoHistory => 'No credit history';

  @override
  String get doesNotFit => 'Does not fit your lend request';

  @override
  String loanFor(String name) {
    return 'Loan for $name';
  }

  @override
  String get whyGrade => 'Why this grade';

  @override
  String get whyGradeHelp =>
      'How strong each part is. We do not show the borrower\'s own numbers.';

  @override
  String get strengthR19 => 'Credit score';

  @override
  String get strengthR20 => 'Room in the monthly budget';

  @override
  String get strengthR21 => 'Steady work or business';

  @override
  String get strengthR22 => 'Pays on time';

  @override
  String get strengthR23 => 'Money kept in the bank';

  @override
  String get strengthR24 => 'Saves regularly';

  @override
  String get strengthR25 => 'Loans repaid here';

  @override
  String get levelStrong => 'Strong';

  @override
  String get levelFair => 'Fair';

  @override
  String get levelWeak => 'Weak';

  @override
  String get levelUnknown => 'Nothing known';

  @override
  String get pledgeTitle => 'Your pledge';

  @override
  String get pledgeRisk =>
      'You can lose all of this money. If the borrower stops paying, nobody pays you back for them.';

  @override
  String get pledgeAccept => 'I understand that I can lose all of this money.';

  @override
  String get pledgeNoMoney => 'A pledge is a promise. No money moves now.';

  @override
  String get pledgeButton => 'Pledge';

  @override
  String pledgeConfirmTitle(String amount) {
    return 'Pledge $amount?';
  }

  @override
  String get keepLooking => 'Go back';

  @override
  String get limitBorrower => 'This is the most you can lend to one borrower.';

  @override
  String get limitLendRequest => 'This is what your lend request has left.';

  @override
  String get limitLeft => 'This is all the loan still needs.';

  @override
  String limitRest(String amount) {
    return 'Take all that is still needed, or leave at least $amount for others.';
  }

  @override
  String get lendLeft => 'Not pledged yet';

  @override
  String get promisedSoFar => 'Promised by lenders';

  @override
  String get lendersSee =>
      'If we approve this, lenders see your first name, the purpose, the loan, your grade and how strong each part of your score is. They never see your phone number, address, ID or income.';

  @override
  String get pledgeActive => 'Promised';

  @override
  String get pledgeActiveHelp =>
      'This loan is still looking for lenders. No money has moved.';

  @override
  String get pledgeFull => 'Loan is full';

  @override
  String get pledgeFullHelp =>
      'Lenders have promised the whole amount. Everyone signs the agreement now. No money has moved.';

  @override
  String get pledgeCancelled => 'Cancelled';

  @override
  String get pledgeCancelledHelp =>
      'You cancelled this pledge. No money moved.';

  @override
  String get pledgeReturned => 'Loan did not happen';

  @override
  String get pledgeReturnedHelp =>
      'No money moved, and the amount is free again.';

  @override
  String get pledgeAmount => 'You promised';

  @override
  String get pledgedOn => 'Promised on';

  @override
  String get cancelPledge => 'Cancel pledge';

  @override
  String get cancelPledgeTitle => 'Cancel this pledge?';

  @override
  String get cancelPledgeBody => 'The amount goes back to your lend request.';

  @override
  String messageBorrowFilled(String amount) {
    return 'Lenders have promised all $amount of your loan. Read and sign the agreement now.';
  }

  @override
  String messageBorrowExpired(String amount) {
    return 'Your loan of $amount did not get enough lenders in time.';
  }

  @override
  String messagePledgeFilled(String amount) {
    return 'The loan you promised $amount for has enough lenders. Read and sign the agreement now.';
  }

  @override
  String messagePledgeReturned(String amount) {
    return 'The loan you promised $amount for will not happen. No money was moved.';
  }

  @override
  String get errorLendRequestNeeded =>
      'Make a lend request first. It must be open before you can pledge.';

  @override
  String get errorDoesNotFit =>
      'This loan has a lower grade or a longer time than your lend request accepts.';

  @override
  String get errorAlreadyPledged =>
      'You already have a pledge for this loan. Cancel it first to change the amount.';

  @override
  String get errorListingFull =>
      'Other lenders were quicker and have promised all of this loan.';

  @override
  String get errorListingClosed => 'This loan is no longer open for lenders.';

  @override
  String get errorOwnListing => 'You cannot lend to yourself.';

  @override
  String get errorBorrowerCap =>
      'This is more than you can lend to one borrower.';

  @override
  String get errorLendRequestLeft =>
      'This is more than your lend request has left.';

  @override
  String get errorAmountLeft =>
      'The loan needs less than this now. Look at the new amount.';

  @override
  String get errorSmallRest =>
      'Too little would be left for another lender. Take all that is still needed, or leave more.';

  @override
  String get errorCannotCancelPledge =>
      'This pledge can no longer be cancelled.';

  @override
  String get errorPurposeNumber =>
      'Leave out phone and ID numbers. Lenders see what you write here.';

  @override
  String get errorNotFound => 'This is no longer open.';

  @override
  String get borrowerLabel => 'Borrower';

  @override
  String get pledgeSigned => 'Everyone has signed';

  @override
  String get pledgeSignedHelp =>
      'The borrower pays the platform fee first. Then we ask you to send your share.';

  @override
  String get readAndSign => 'Read and sign';

  @override
  String get seeAgreement => 'See the agreement';

  @override
  String get agreementTitle => 'The agreement';

  @override
  String get agreementHelp =>
      'Read it, then sign with a code we send to your phone.';

  @override
  String get agreementSignedHelp => 'You have signed. We wait for the others.';

  @override
  String get agreementDoneHelp => 'Everyone has signed.';

  @override
  String get agreementOverHelp => 'This agreement is no longer open.';

  @override
  String get youAre => 'You are';

  @override
  String get theBorrower => 'The borrower';

  @override
  String lenderNumber(int number) {
    return 'Lender $number';
  }

  @override
  String signerIsYou(String name) {
    return '$name (you)';
  }

  @override
  String get yourShare => 'Your share';

  @override
  String get signUntil => 'Last day to sign';

  @override
  String get whoSigned => 'Who has signed';

  @override
  String get signed => 'Signed';

  @override
  String get notSigned => 'Not yet';

  @override
  String get readAgreement => 'Read the agreement';

  @override
  String get openItFirst =>
      'Open the agreement first. Then you can tick the box.';

  @override
  String get haveRead => 'I have read the agreement and I agree.';

  @override
  String get sendSigningCode => 'Send me a code';

  @override
  String get codeSentHelp =>
      'We sent a 6-digit code to your phone. It works for this agreement only.';

  @override
  String get sendAnotherCode => 'Send another code';

  @override
  String get signButton => 'Sign';

  @override
  String get pdfFailed => 'This file could not be shown.';

  @override
  String messageBorrowSign(String amount, String until) {
    return 'Please sign the agreement for your loan of $amount. The last day is $until.';
  }

  @override
  String messagePledgeSign(String amount, String until) {
    return 'Please sign the agreement for the loan you promised $amount for. The last day is $until.';
  }

  @override
  String messageBorrowSigned(String amount) {
    return 'Everyone has signed the agreement for your loan of $amount. Next, you pay the platform fee.';
  }

  @override
  String messagePledgeSigned(String amount) {
    return 'Everyone has signed the agreement for the loan you promised $amount for.';
  }

  @override
  String messageBorrowUnsigned(String amount) {
    return 'Not everyone signed the agreement for your loan of $amount in time.';
  }

  @override
  String get errorAgreementNotReady =>
      'The agreement is not ready yet. Try again in a moment.';

  @override
  String get errorAgreementChanged =>
      'Something is wrong with this file, so nobody can sign it. Contact support.';

  @override
  String get errorSigningClosed => 'This agreement can no longer be signed.';

  @override
  String get errorRateNotAllowed =>
      'The interest of this loan is above the highest rate allowed today, so it cannot be signed.';

  @override
  String get errorAlreadySigned => 'You have already signed this agreement.';

  @override
  String get statusFeeHelp =>
      'Everyone has signed. Pay the platform fee, then the lenders send their money.';

  @override
  String get payTitle => 'Your payment';

  @override
  String sendShare(String amount) {
    return 'Send $amount now';
  }

  @override
  String payFee(String amount) {
    return 'Pay the fee of $amount';
  }

  @override
  String payLastDay(String date) {
    return 'Last day: $date';
  }

  @override
  String get sendShareBody =>
      'The money goes from your bank account to an escrow account, and from there to the borrower. If the loan does not happen, you get it back.';

  @override
  String get payFeeBody =>
      'The money goes from your bank account to the platform. If the loan does not happen, you get it back.';

  @override
  String get sendYes => 'Send';

  @override
  String get payYes => 'Pay';

  @override
  String get feeCancelled =>
      'The last payment did not work. You can try again.';

  @override
  String payAsked(String amount) {
    return 'Your $amount is on its way. We wait for the confirmation.';
  }

  @override
  String get lookAgain => 'Look again';

  @override
  String shareArrived(String amount) {
    return 'Your $amount has arrived. We wait for the other lenders.';
  }

  @override
  String feePaid(String amount) {
    return 'You paid the fee of $amount.';
  }

  @override
  String shareFailed(String amount) {
    return 'Your transfer of $amount failed. No money left your bank account.';
  }

  @override
  String payRefunding(String amount) {
    return 'Your $amount is on its way back to you.';
  }

  @override
  String payRefunded(String amount) {
    return 'Your $amount was paid back to you.';
  }

  @override
  String get pledgeSend => 'Send your share';

  @override
  String get pledgeSendHelp =>
      'The borrower has paid the fee. Now every lender sends their share.';

  @override
  String get pledgeSent => 'Share sent';

  @override
  String get pledgeSentHelp =>
      'The borrower is paid when every share has arrived.';

  @override
  String get pledgeLent => 'Lent';

  @override
  String get pledgeLentHelp =>
      'The borrower was paid. This part of the loan is yours.';

  @override
  String get pledgeBackHelp =>
      'There is no loan. Below you see where your money is.';

  @override
  String messageBorrowFee(String amount, String until) {
    return 'Please pay the platform fee of $amount. The last day is $until.';
  }

  @override
  String messageBorrowPaid(String amount) {
    return '$amount was sent to your bank account. Your loan has started.';
  }

  @override
  String messageBorrowRefunded(String amount) {
    return 'Your loan of $amount will not happen. If you paid the platform fee, you get it back.';
  }

  @override
  String messagePledgeSend(String amount, String until) {
    return 'Please send $amount for the loan you promised it for. The last day is $until.';
  }

  @override
  String messagePledgeLent(String amount) {
    return 'The borrower was paid. $amount of the loan is yours now.';
  }

  @override
  String messagePledgeFailed(String amount) {
    return 'Your transfer of $amount failed, so the loan will not happen. No money left your bank account.';
  }

  @override
  String messagePledgeRefund(String amount) {
    return 'The loan will not happen. Your $amount is on its way back to you.';
  }

  @override
  String messagePledgeRefunded(String amount) {
    return '$amount is back in your bank account.';
  }

  @override
  String get errorPaymentNotDue =>
      'This payment is not needed now. Open the page again to see where it is.';

  @override
  String get myLoans => 'My loans';

  @override
  String get myLoansHelp => 'What you owe, and paying it back';

  @override
  String get noMyLoans =>
      'You have no loans yet. A loan starts when the money is in your bank account.';

  @override
  String get loanTitle => 'The loan';

  @override
  String get loanActive => 'Running';

  @override
  String get loanActiveHelp => 'Pay each instalment on its day or before.';

  @override
  String get loanLate => 'Payment is late';

  @override
  String get loanLateHelp =>
      'An instalment was not paid on its day. Please pay it as soon as you can.';

  @override
  String get loanDefaulted => 'Very late';

  @override
  String get loanDefaultedHelp =>
      'Your payments are late for a long time. Please pay as soon as you can. One instalment at a time is fine.';

  @override
  String get loanWrittenOff => 'Written off';

  @override
  String get loanWrittenOffHelp =>
      'Your lenders count this money as lost. You still owe it, and you can still pay it here.';

  @override
  String get loanWrittenOffPaidHelp =>
      'This loan was written off, but you have paid back all of it since. Nothing is owed any more.';

  @override
  String get loanClosed => 'Paid back';

  @override
  String get loanClosedHelp =>
      'You have paid back the whole loan. Nothing is owed any more.';

  @override
  String get lentActiveHelp =>
      'The borrower pays once a month. You get your part each time.';

  @override
  String get lentLateHelp =>
      'The borrower has not paid an instalment on its day.';

  @override
  String get lentDefaulted => 'Defaulted';

  @override
  String get lentDefaultedHelp =>
      'The borrower has not paid for a long time. You may lose the money that is still out.';

  @override
  String get lentWrittenOffHelp =>
      'This loan was given up, so the money under \"Lost\" is gone. If the borrower still pays, you get your part.';

  @override
  String get lentClosedHelp => 'The borrower has paid back the whole loan.';

  @override
  String get instalmentPaid => 'Paid';

  @override
  String get instalmentUnderWay => 'On its way';

  @override
  String get instalmentLate => 'Late';

  @override
  String get instalmentOpen => 'To pay';

  @override
  String get instalmentNotNeeded => 'Not needed';

  @override
  String instalmentNumber(int number) {
    return 'Instalment $number';
  }

  @override
  String get nextPayment => 'Next payment';

  @override
  String nextPaymentLine(String amount, String date) {
    return 'Next: $amount on $date';
  }

  @override
  String get dueDate => 'Due date';

  @override
  String payNow(String amount) {
    return 'Pay $amount now';
  }

  @override
  String payQuestion(String amount) {
    return 'Pay $amount?';
  }

  @override
  String get payInstalmentBody =>
      'The money goes from your bank account to an escrow account, and from there to your lenders.';

  @override
  String paymentLate(String date) {
    return 'This was due on $date. Please pay it as soon as you can.';
  }

  @override
  String paymentOpensOn(String date) {
    return 'You can pay this from $date on.';
  }

  @override
  String get paymentFailedBefore =>
      'The last payment did not work. No money left your bank account. You can try again.';

  @override
  String paidBackPart(String paid, String left) {
    return '$paid paid, $left still to pay';
  }

  @override
  String get loanTableNotReady =>
      'Your payment table is being prepared. Look again in a moment.';

  @override
  String get payOffTitle => 'Pay everything back early';

  @override
  String get payOffHelp =>
      'You pay interest only up to today. Then the loan is closed.';

  @override
  String get payOffAsk => 'See what it costs today';

  @override
  String payOffBody(String principal, String interest) {
    return '$principal of the loan and $interest interest up to today. After this the loan is closed.';
  }

  @override
  String payOffFrom(String date) {
    return 'You paid an instalment before its day. You can pay everything back from $date on.';
  }

  @override
  String get paymentHistory => 'What you have paid';

  @override
  String get wholeRest => 'Everything that was left';

  @override
  String ofThisInterest(String amount) {
    return 'Of this, $amount is interest';
  }

  @override
  String get allInstalments => 'All instalments';

  @override
  String get paidOutOn => 'Paid out on';

  @override
  String get closedOn => 'Paid back on';

  @override
  String get seeLoan => 'See my loan';

  @override
  String get seeEarnings => 'See what came back';

  @override
  String get myEarnings => 'My earnings';

  @override
  String get myEarningsHelp => 'What you lent, and what came back';

  @override
  String get noLentLoans =>
      'You have not lent anything yet. A loan shows here when its borrower is paid.';

  @override
  String get lentLoans => 'Your loans';

  @override
  String receivedSoFar(String amount) {
    return '$amount received so far';
  }

  @override
  String get totalLent => 'Lent';

  @override
  String get totalReceived => 'Received';

  @override
  String get totalInterestEarned => 'Of this, interest';

  @override
  String get totalToCome => 'Still to come';

  @override
  String get totalLate => 'Of this, late';

  @override
  String get totalLost => 'Lost';

  @override
  String get toComeRisk =>
      '\"Still to come\" is what you get if every borrower pays. It is not certain: you can lose this money.';

  @override
  String get yourPart => 'Your part of it';

  @override
  String get receivedPayments => 'What came back';

  @override
  String get nothingReceived =>
      'Nothing yet. The first payment comes a month after the payout.';

  @override
  String messageLoanDueSoon(String amount, String until) {
    return 'Your next payment of $amount is due on $until.';
  }

  @override
  String messageLoanDueToday(String amount, String until) {
    return 'Your payment of $amount is due today, $until.';
  }

  @override
  String messageLoanPaymentArrived(String amount) {
    return 'Your payment of $amount has arrived. Thank you.';
  }

  @override
  String messageLoanPaymentFailed(String amount) {
    return 'Your payment of $amount did not work. No money left your bank account. Please try again.';
  }

  @override
  String messageLoanClosed(String amount) {
    return 'You have paid back your whole loan of $amount. Thank you.';
  }

  @override
  String messageLoanLate(String amount, String until) {
    return '$amount of your loan is late. The oldest payment was due on $until. Please pay as soon as you can.';
  }

  @override
  String get messageLoanCaughtUp =>
      'Thank you. Your late payments have arrived, and your loan is up to date.';

  @override
  String messageLoanDefaulted(String days) {
    return 'Your loan is more than $days days late. Please pay as soon as you can. You can still pay one instalment at a time.';
  }

  @override
  String messageLoanWrittenOff(String amount) {
    return 'Your lenders now count $amount of your loan as lost. You still owe it, and you can still pay it in the app.';
  }

  @override
  String messageLentPaid(String amount, String principal, String interest) {
    return '$amount is in your bank account: $principal of the money you lent and $interest interest.';
  }

  @override
  String messageLentClosed(String amount) {
    return 'The borrower has paid back the whole loan that you lent $amount for.';
  }

  @override
  String messageLentLate(String amount, String until) {
    return 'The borrower has not paid the instalment of $until for the loan you lent $amount for. We remind them. You can lose money if they do not pay.';
  }

  @override
  String messageLentCaughtUp(String amount) {
    return 'The borrower has paid what was late for the loan you lent $amount for.';
  }

  @override
  String messageLentDefaulted(String amount, String days, String left) {
    return 'The loan you lent $amount for is more than $days days late. $left of your money is still out, and you may lose it.';
  }

  @override
  String messageLentWrittenOff(String amount, String lost) {
    return 'The loan you lent $amount for was written off. You have lost $lost. If the borrower still pays, you get your part.';
  }

  @override
  String messageLentRecovered(
    String amount,
    String principal,
    String interest,
  ) {
    return '$amount from the loan that was written off is in your bank account: $principal of the money you lent and $interest interest.';
  }

  @override
  String get errorAmountChanged =>
      'The amount has changed. Look at what it costs now.';

  @override
  String get errorPayoffNotYet =>
      'You paid an instalment before its day. You can pay everything back from that day on.';

  @override
  String get errorBooksNotReady =>
      'Your last payment is still being booked. Try again in a moment.';

  @override
  String get homeHelp => 'Help and facts';

  @override
  String get complaintsTitle => 'Complaints';

  @override
  String get complaintsHelp => 'Tell us what went wrong. A person answers.';

  @override
  String get complaintNew => 'Send a complaint';

  @override
  String get complaintNewHelp => 'Our team reads it and answers in the app.';

  @override
  String get noComplaints => 'You have not sent a complaint.';

  @override
  String get complaintTopic => 'What is it about?';

  @override
  String get complaintText => 'What went wrong?';

  @override
  String get complaintTextHelp =>
      'Never write your password or a code from an SMS.';

  @override
  String get complaintSend => 'Send';

  @override
  String get complaintOpen => 'Waiting for an answer';

  @override
  String get complaintAnswered => 'Answered';

  @override
  String complaintSentOn(String date) {
    return 'Sent on $date';
  }

  @override
  String complaintDue(String date) {
    return 'Our team answers by $date. You get a message then.';
  }

  @override
  String get complaintAnswer => 'Our answer';

  @override
  String get complaintYours => 'What you wrote';

  @override
  String get topicPayment => 'A payment';

  @override
  String get topicLoan => 'A loan or a request';

  @override
  String get topicAccount => 'My account or ID check';

  @override
  String get topicStaff => 'How I was treated';

  @override
  String get topicOther => 'Something else';

  @override
  String messageComplaintAnswered(String until) {
    return 'We have answered the complaint you sent on $until.';
  }

  @override
  String get figuresTitle => 'How our loans are doing';

  @override
  String get figuresLinkHelp => 'Late loans and losses, for everyone to see';

  @override
  String figuresAsOf(String date) {
    return 'All loans on this platform together, on $date. No names.';
  }

  @override
  String get figuresRisk =>
      'Lenders can lose money. What happened so far does not tell what comes next.';

  @override
  String get figuresNoLoans => 'No loan was paid out yet.';

  @override
  String get figuresLate => 'Late loans';

  @override
  String get figuresRunning => 'Running loans';

  @override
  String get figuresStillOut => 'Money not back yet';

  @override
  String get figuresLateLoans => 'Loans that are late';

  @override
  String get figuresLateMoney => 'Money in late loans';

  @override
  String figuresVeryLate(int days) {
    return 'More than $days days late';
  }

  @override
  String get figuresLosses => 'Losses';

  @override
  String get figuresLent => 'All money lent so far';

  @override
  String get figuresWrittenOff => 'Loans written off';

  @override
  String get figuresLost => 'Money lost';

  @override
  String get figuresHelp =>
      'Without interest. The part of money in late loans is of the money not back yet. The part lost is of all money lent so far.';

  @override
  String get figuresMonths => 'Month by month';

  @override
  String figuresMonthLate(String part) {
    return 'In late loans: $part';
  }

  @override
  String figuresMonthLost(String part) {
    return 'Lost so far: $part';
  }

  @override
  String get bankAccountTitle => 'My bank account';

  @override
  String get bankAccountHelp =>
      'Your payments come from this account, and money for you goes to it.';

  @override
  String get bankAccountFirst =>
      'Add your bank account first. Your payments come from it, and money for you goes to it.';

  @override
  String get bankLabel => 'Bank';

  @override
  String get accountNumber => 'Account number';

  @override
  String get accountHolder => 'Account holder';

  @override
  String get accountHolderHelp =>
      'This is the name on your ID. You can only use an account in your own name.';

  @override
  String get bankAccountConsent =>
      'I agree that the bank checks whether this account is mine.';

  @override
  String get saveAndContinue => 'Save and continue';

  @override
  String get saveBankAccount => 'Save account';

  @override
  String get changeBankAccount => 'Use another account';

  @override
  String get keepBankAccount => 'Keep the old account';

  @override
  String get errorAccountNumber => 'Enter 8 to 20 digits.';

  @override
  String get errorAccountNeeded => 'Add your bank account first.';

  @override
  String get errorAccountNotYours =>
      'The bank says that this account is not in your name. Check the bank and the number.';

  @override
  String get errorAccountInUse =>
      'A transfer of yours is under way. Try again when it has arrived.';

  @override
  String accountEnding(String ending) {
    return 'Ending $ending';
  }

  @override
  String payFrom(String bank, String ending) {
    return 'From: $bank, ending $ending';
  }

  @override
  String get myLimitTitle => 'Your borrowing limit';

  @override
  String get myLimitHelp =>
      'See your credit score and how much you can borrow, before you ask for a loan.';

  @override
  String get myLimitCheck => 'Check my limit';

  @override
  String get myLimitCheckHelp =>
      'We look at your credit history, income and bank account. This is not a loan request, and lenders do not see it.';

  @override
  String get myLimitConsent =>
      'I agree that my credit history, income and bank account are checked to work out my limit.';

  @override
  String myLimitRange(String min, String max) {
    return '$min to $max';
  }

  @override
  String myLimitEstimate(int months) {
    return 'An estimate for $months months, not a promise. The amount and the length can change the answer, and a larger loan can lower your grade.';
  }

  @override
  String get myLimitTeam =>
      'Our team looks at your request before you get an answer.';

  @override
  String get myLimitNotNow => 'You cannot borrow right now.';

  @override
  String get myLimitTips =>
      'What can help: pay loans and bills on time, and pay back other loans first.';

  @override
  String myLimitScoreOf(int score, int best) {
    return '$score of $best';
  }

  @override
  String get myLimitScoreNeeded => 'Score needed today';

  @override
  String get myLimitRoom => 'Monthly payment you can carry';

  @override
  String myLimitHelps(String parts) {
    return 'What helps you: $parts';
  }

  @override
  String myLimitBetter(String parts) {
    return 'Can be better: $parts';
  }

  @override
  String myLimitDates(String checked, String until) {
    return 'Checked on $checked. Valid until $until.';
  }

  @override
  String get myLimitPrivate =>
      'Only you see your score. Lenders see your grade.';

  @override
  String get myLimitAsk => 'Ask for a loan';

  @override
  String get myLimitAgain => 'Check again';

  @override
  String greetMorning(String name) {
    return 'Good morning, $name';
  }

  @override
  String greetAfternoon(String name) {
    return 'Good afternoon, $name';
  }

  @override
  String greetEvening(String name) {
    return 'Good evening, $name';
  }

  @override
  String get navHome => 'Home';

  @override
  String get navLoans => 'Loans';

  @override
  String get navEarnings => 'Earnings';

  @override
  String get navRequests => 'Requests';

  @override
  String get navProfile => 'Profile';

  @override
  String get navNew => 'Borrow or lend';

  @override
  String get modeBorrow => 'Borrowing';

  @override
  String get modeLend => 'Lending';

  @override
  String get leftToPay => 'Left to pay';

  @override
  String paidBackPercent(int percent) {
    return '$percent% paid back';
  }

  @override
  String get payNowShort => 'Pay now';

  @override
  String get hideAmounts => 'Hide amounts';

  @override
  String get showAmounts => 'Show amounts';

  @override
  String get startBorrowTitle => 'Start your first loan';

  @override
  String get startBorrowHelp =>
      'Borrow from people in Nepal. You see every cost before you send anything.';

  @override
  String get allPaidTitle => 'Everything is paid back';

  @override
  String get allPaidHelp => 'You owe nothing now.';

  @override
  String get startLendTitle => 'Start lending small amounts';

  @override
  String get startLendHelp =>
      'You choose who gets your money. You can lose what you lend.';

  @override
  String get youHaveLent => 'You have lent';

  @override
  String dueInDays(int days) {
    String _temp0 = intl.Intl.pluralLogic(
      days,
      locale: localeName,
      other: 'Due in $days days',
      one: 'Due tomorrow',
      zero: 'Due today',
    );
    return '$_temp0';
  }

  @override
  String expectedInDays(int days) {
    String _temp0 = intl.Intl.pluralLogic(
      days,
      locale: localeName,
      other: 'Expected in $days days',
      one: 'Expected tomorrow',
      zero: 'Expected today',
    );
    return '$_temp0';
  }

  @override
  String get nextToCome => 'Next payment to you';

  @override
  String runningLoans(int count) {
    String _temp0 = intl.Intl.pluralLogic(
      count,
      locale: localeName,
      other: 'Running loans',
      one: 'Running loan',
    );
    return '$_temp0';
  }

  @override
  String get lastPayment => 'Last payment';

  @override
  String get seeAll => 'See all';

  @override
  String instalmentsPaid(int paid, int total) {
    return '$paid of $total instalments paid';
  }

  @override
  String limitUpTo(String amount) {
    return 'You may be able to borrow up to $amount';
  }

  @override
  String get limitNote => 'An estimate, not a promise.';

  @override
  String get seeDetails => 'See details';

  @override
  String get interestReceived => 'Interest received';

  @override
  String get lookTitle => 'Look';

  @override
  String get lookDanphe => 'Danphe';

  @override
  String get lookDanpheHelp => 'Green and copper, with the Dhaka pattern';

  @override
  String get lookBlue => 'Blue';

  @override
  String get lookBlueHelp => 'Navy and blue, clean and bright';

  @override
  String get signInHelp =>
      'Sign up or sign in with your mobile number. We send you a 6-digit code.';

  @override
  String get faceTitle => 'Face check';

  @override
  String get faceInside => 'Keep your face inside the outline.';

  @override
  String get faceHold => 'Hold still for the photo';

  @override
  String get faceSteps => 'What to do';

  @override
  String get closeScan => 'Stop the scan';
}
