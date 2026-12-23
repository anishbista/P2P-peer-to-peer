/// Mirrors `Application` and its parts in docs/openapi.yaml.
library;

enum RegistrationStep {
  personal('personal'),
  nidUpload('nid_upload'),
  nidConfirm('nid_confirm'),
  face('face'),
  income('income'),
  tds('tds'),
  review('review'),
  biometric('biometric'),
  done('done');

  const RegistrationStep(this.key);
  final String key;

  static RegistrationStep fromKey(String key) =>
      values.firstWhere((step) => step.key == key);

  /// Mobile number and OTP are steps 1 and 2.
  int get number => index + 3;

  static const total = 10;

  /// The steps listed on the review screen.
  static const reviewable = [
    personal,
    nidUpload,
    nidConfirm,
    face,
    income,
    tds,
  ];
}

enum RegistrationStatus {
  inProgress('in_progress'),
  submitted('submitted'),
  approved('approved'),
  rejected('rejected');

  const RegistrationStatus(this.key);
  final String key;

  static RegistrationStatus fromKey(String key) =>
      values.firstWhere((status) => status.key == key);
}

/// Dates travel as `yyyy-MM-dd`.
String dateToJson(DateTime date) => date.toIso8601String().substring(0, 10);

class Registration {
  const Registration({
    required this.phone,
    required this.status,
    required this.currentStep,
    required this.completedSteps,
    this.personal,
    this.nid,
    this.income,
    this.tds,
    this.tdsSkipped = false,
    this.rejectionReason = '',
    this.hasPassword = false,
    this.roles = const {},
  });

  factory Registration.fromJson(Map<String, dynamic> json) {
    T? part<T>(String key, T Function(Map<String, dynamic>) parse) =>
        json[key] == null ? null : parse(json[key] as Map<String, dynamic>);

    return Registration(
      phone: json['phone'] as String,
      status: RegistrationStatus.fromKey(json['status'] as String),
      currentStep: RegistrationStep.fromKey(json['current_step'] as String),
      completedSteps: {
        for (final key in json['completed_steps'] as List)
          RegistrationStep.fromKey(key as String),
      },
      personal: part('personal', PersonalDetails.fromJson),
      nid: part('nid', NidDetails.fromJson),
      income: part('income', IncomeDetails.fromJson),
      tds: part('tds', TdsDetails.fromJson),
      tdsSkipped: json['tds_skipped'] as bool,
      rejectionReason: json['rejection_reason'] as String,
      hasPassword: json['has_password'] as bool,
      roles: {for (final role in json['roles'] as List) role as String},
    );
  }

  final String phone;
  final RegistrationStatus status;
  final RegistrationStep currentStep;
  final Set<RegistrationStep> completedSteps;
  final PersonalDetails? personal;
  final NidDetails? nid;
  final IncomeDetails? income;
  final TdsDetails? tds;
  final bool tdsSkipped;

  /// Written by the admin; empty unless rejected.
  final String rejectionReason;
  final bool hasPassword;

  /// Empty before approval.
  final Set<String> roles;

  bool get canBorrow => roles.contains('Borrower');
  bool get canLend => roles.contains('Lender');
}

class PersonalDetails {
  const PersonalDetails({
    required this.firstName,
    required this.middleName,
    required this.lastName,
    required this.dateOfBirth,
    required this.gender,
    required this.email,
    required this.province,
    required this.district,
    required this.municipality,
    required this.ward,
  });

  factory PersonalDetails.fromJson(Map<String, dynamic> json) =>
      PersonalDetails(
        firstName: json['first_name'] as String,
        middleName: json['middle_name'] as String,
        lastName: json['last_name'] as String,
        dateOfBirth: DateTime.parse(json['date_of_birth'] as String),
        gender: json['gender'] as String,
        email: json['email'] as String,
        province: json['province'] as String,
        district: json['district'] as String,
        municipality: json['municipality'] as String,
        ward: json['ward'] as int,
      );

  final String firstName;
  final String middleName;
  final String lastName;
  final DateTime dateOfBirth;
  final String gender;
  final String email;
  final String province;
  final String district;
  final String municipality;
  final int ward;

  Map<String, dynamic> toJson() => {
    'first_name': firstName,
    'middle_name': middleName,
    'last_name': lastName,
    'date_of_birth': dateToJson(dateOfBirth),
    'gender': gender,
    'email': email,
    'province': province,
    'district': district,
    'municipality': municipality,
    'ward': ward,
  };
}

/// Read from the card; the text may be empty when a field was unreadable.
class NidDetails {
  const NidDetails({
    required this.nidNumber,
    required this.fullName,
    required this.fullNameNe,
    required this.dateOfBirth,
    required this.gender,
    required this.citizenshipNumber,
    required this.permanentAddress,
    required this.fatherName,
    required this.motherName,
  });

  factory NidDetails.fromJson(Map<String, dynamic> json) => NidDetails(
    nidNumber: json['nid_number'] as String,
    fullName: json['full_name'] as String,
    fullNameNe: json['full_name_ne'] as String,
    dateOfBirth: json['date_of_birth'] == null
        ? null
        : DateTime.parse(json['date_of_birth'] as String),
    gender: json['gender'] as String,
    citizenshipNumber: json['citizenship_number'] as String,
    permanentAddress: json['permanent_address'] as String,
    fatherName: json['father_name'] as String,
    motherName: json['mother_name'] as String,
  );

  final String nidNumber;
  final String fullName;
  final String fullNameNe;
  final DateTime? dateOfBirth;
  final String gender;
  final String citizenshipNumber;
  final String permanentAddress;
  final String fatherName;
  final String motherName;

  Map<String, dynamic> toJson() => {
    'nid_number': nidNumber,
    'full_name': fullName,
    'full_name_ne': fullNameNe,
    'date_of_birth': dateOfBirth == null ? null : dateToJson(dateOfBirth!),
    'gender': gender,
    'citizenship_number': citizenshipNumber,
    'permanent_address': permanentAddress,
    'father_name': fatherName,
    'mother_name': motherName,
  };
}

/// Money stays a string from the form to the API; never a double.
class IncomeDetails {
  const IncomeDetails({
    required this.source,
    required this.organization,
    required this.designation,
    required this.employmentType,
    required this.yearsOfService,
    required this.monthlyIncome,
    required this.otherIncome,
    required this.pan,
  });

  factory IncomeDetails.fromJson(Map<String, dynamic> json) => IncomeDetails(
    source: json['source'] as String,
    organization: json['organization'] as String,
    designation: json['designation'] as String,
    employmentType: json['employment_type'] as String,
    yearsOfService: json['years_of_service'] as int?,
    monthlyIncome: json['monthly_income'] as String,
    otherIncome: json['other_income'] as String?,
    pan: json['pan'] as String,
  );

  static const salary = 'salary';

  final String source;
  final String organization;
  final String designation;
  final String employmentType;
  final int? yearsOfService;
  final String monthlyIncome;
  final String? otherIncome;
  final String pan;

  Map<String, dynamic> toJson() => {
    'source': source,
    'organization': organization,
    'designation': designation,
    'employment_type': employmentType,
    'years_of_service': yearsOfService,
    'monthly_income': monthlyIncome,
    'other_income': otherIncome,
    'pan': pan,
  };
}

class TdsDetails {
  const TdsDetails({
    required this.fiscalYear,
    required this.employer,
    required this.pan,
    required this.grossIncome,
    required this.taxDeducted,
  });

  factory TdsDetails.fromJson(Map<String, dynamic> json) => TdsDetails(
    fiscalYear: json['fiscal_year'] as String,
    employer: json['employer'] as String,
    pan: json['pan'] as String,
    grossIncome: json['gross_income'] as String? ?? '',
    taxDeducted: json['tax_deducted'] as String? ?? '',
  );

  final String fiscalYear;
  final String employer;
  final String pan;
  final String grossIncome;
  final String taxDeducted;

  Map<String, dynamic> toJson() => {
    'fiscal_year': fiscalYear,
    'employer': employer,
    'pan': pan,
    'gross_income': grossIncome,
    'tax_deducted': taxDeducted,
  };
}
