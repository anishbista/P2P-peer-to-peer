import uuid

from django.conf import settings
from django.db import models


def private_upload_path(instance, filename):
    """Random name, so stored KYC images reveal nothing about the user."""
    extension = filename.rsplit(".", 1)[-1].lower()
    return f"registration/{uuid.uuid4().hex}.{extension}"


class OtpRequest(models.Model):
    phone = models.CharField(max_length=14, db_index=True)
    code_hash = models.CharField(max_length=128)
    attempts = models.PositiveSmallIntegerField(default=0)
    terms_version = models.CharField(max_length=20)
    # What the code is for. Empty: signing in, or a forgotten password.
    purpose = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.phone


class Application(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress"
        SUBMITTED = "submitted"
        APPROVED = "approved"
        REJECTED = "rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="registration"
    )
    status = models.CharField(max_length=20, choices=Status, default=Status.IN_PROGRESS)
    # Empty for users added by an admin, until they accept the terms in the app.
    terms_version = models.CharField(max_length=20, blank=True)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    tds_skipped = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(null=True, blank=True)
    # None = the user has not answered the fingerprint step yet.
    biometric_enabled = models.BooleanField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.username


class Gender(models.TextChoices):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class PersonalDetail(models.Model):
    class Province(models.TextChoices):
        KOSHI = "koshi"
        MADHESH = "madhesh"
        BAGMATI = "bagmati"
        GANDAKI = "gandaki"
        LUMBINI = "lumbini"
        KARNALI = "karnali"
        SUDURPASHCHIM = "sudurpashchim"

    application = models.OneToOneField(
        Application, on_delete=models.CASCADE, related_name="personal"
    )
    first_name = models.CharField(max_length=60)
    middle_name = models.CharField(max_length=60, blank=True)
    last_name = models.CharField(max_length=60)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=Gender)
    email = models.EmailField(blank=True)
    province = models.CharField(max_length=20, choices=Province)
    district = models.CharField(max_length=60)
    municipality = models.CharField(max_length=100)
    ward = models.PositiveSmallIntegerField()

    @property
    def full_name(self) -> str:
        return " ".join(filter(None, [self.first_name, self.middle_name, self.last_name]))

    def __str__(self):
        return str(self.application)


class NidDocument(models.Model):
    """Text fields hold the extracted values until the user confirms (or corrects) them."""

    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="nid")
    front_image = models.ImageField(upload_to=private_upload_path)
    nid_number = models.CharField(max_length=20, blank=True)
    full_name = models.CharField(max_length=180, blank=True)
    full_name_ne = models.CharField(max_length=180, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender, blank=True)
    citizenship_number = models.CharField(max_length=30, blank=True)
    permanent_address = models.CharField(max_length=250, blank=True)
    father_name = models.CharField(max_length=180, blank=True)
    mother_name = models.CharField(max_length=180, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return str(self.application)


class FaceCheck(models.Model):
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="face")
    selfie = models.ImageField(upload_to=private_upload_path)
    verified_at = models.DateTimeField()

    def __str__(self):
        return str(self.application)


class IncomeDetail(models.Model):
    class Source(models.TextChoices):
        SALARY = "salary"
        BUSINESS = "business"
        SELF_EMPLOYED = "self_employed"
        AGRICULTURE = "agriculture"
        REMITTANCE = "remittance"
        OTHER = "other"

    class EmploymentType(models.TextChoices):
        PERMANENT = "permanent"
        CONTRACT = "contract"
        PART_TIME = "part_time"

    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="income")
    source = models.CharField(max_length=20, choices=Source)
    organization = models.CharField(max_length=150, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    employment_type = models.CharField(max_length=20, choices=EmploymentType, blank=True)
    years_of_service = models.PositiveSmallIntegerField(null=True, blank=True)
    monthly_income = models.DecimalField(max_digits=14, decimal_places=2)
    other_income = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    pan = models.CharField(max_length=9, blank=True)

    def __str__(self):
        return str(self.application)


class TdsCertificate(models.Model):
    """Like NidDocument: extracted values until the user confirms them."""

    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="tds")
    image = models.ImageField(upload_to=private_upload_path)
    fiscal_year = models.CharField(max_length=7, blank=True)
    employer = models.CharField(max_length=150, blank=True)
    pan = models.CharField(max_length=9, blank=True)
    gross_income = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    tax_deducted = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return str(self.application)
