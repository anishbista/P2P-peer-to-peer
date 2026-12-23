from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm

from accounts.services import clear_login_attempts, count_login_attempt
from registration.exceptions import RegistrationError
from registration.models import IncomeDetail, NidDocument, PersonalDetail, TdsCertificate


class LoginForm(AdminAuthenticationForm):
    """Staff only, with the same limit on wrong passwords as the app."""

    def clean(self):
        username = self.cleaned_data.get("username")
        if not username or not self.cleaned_data.get("password"):
            return self.cleaned_data  # the empty field already has its own error
        try:
            count_login_attempt(username)
        except RegistrationError as error:
            raise forms.ValidationError(error.message) from error
        cleaned = super().clean()  # raises unless the password is right
        clear_login_attempts(username)
        return cleaned


class PhoneForm(forms.Form):
    phone = forms.CharField(
        label="Mobile number",
        max_length=20,
        widget=forms.TextInput(attrs={"inputmode": "tel", "placeholder": "98XXXXXXXX"}),
    )


def date_input():
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class PersonalForm(forms.ModelForm):
    ward = forms.IntegerField(label="Ward number", min_value=1, max_value=33)

    class Meta:
        model = PersonalDetail
        exclude = ["application"]
        widgets = {"date_of_birth": date_input()}
        labels = {"date_of_birth": "Date of birth (AD)"}


class ConfirmedForm(forms.ModelForm):
    """The model allows blanks until the user confirms; an edited record must be complete."""

    optional = set()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.required = name not in self.optional


class NidForm(ConfirmedForm):
    optional = {"full_name_ne"}

    class Meta:
        model = NidDocument
        exclude = ["application", "front_image", "confirmed_at"]
        widgets = {"date_of_birth": date_input()}
        labels = {
            "nid_number": "National ID number",
            "full_name": "Full name (English)",
            "full_name_ne": "Full name (Nepali)",
            "date_of_birth": "Date of birth (AD)",
            "father_name": "Father's name",
            "mother_name": "Mother's name",
        }


class IncomeForm(forms.ModelForm):
    class Meta:
        model = IncomeDetail
        exclude = ["application"]
        labels = {
            "source": "Income source",
            "organization": "Organization or business name",
            "employment_type": "Job type",
            "monthly_income": "Monthly income (NPR)",
            "other_income": "Other monthly income (NPR)",
            "pan": "PAN number",
        }


class TdsForm(ConfirmedForm):
    fiscal_year = forms.RegexField(
        r"^[0-9]{4}/[0-9]{2}$", label="Fiscal year (BS)", help_text="For example 2082/83"
    )

    class Meta:
        model = TdsCertificate
        exclude = ["application", "image", "confirmed_at"]
        labels = {
            "pan": "PAN number",
            "gross_income": "Gross income (NPR)",
            "tax_deducted": "Tax deducted (NPR)",
        }


SECTION_FORMS = {"personal": PersonalForm, "nid": NidForm, "income": IncomeForm, "tds": TdsForm}
