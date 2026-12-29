from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import BaseUserCreationForm

from accounts.services import clear_login_attempts, count_login_attempt
from core.exceptions import DomainError
from core.models import STAFF_ROLES
from core.setting_fields import APPROVAL_MODES, BASE_FIELDS, FIXED, SCENARIO_FIELDS
from registration.models import IncomeDetail, NidDocument, PersonalDetail, TdsCertificate


class LoginForm(AdminAuthenticationForm):
    """Staff only, with the same limit on wrong passwords as the app."""

    def clean(self):
        username = self.cleaned_data.get("username")
        if not username or not self.cleaned_data.get("password"):
            return self.cleaned_data  # the empty field already has its own error
        try:
            count_login_attempt(username)
        except DomainError as error:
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


def roles_field(roles):
    return forms.MultipleChoiceField(
        label="Roles",
        choices=[(role.value, role.label) for role in roles],
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )


class RolesForm(forms.Form):
    def __init__(self, *args, roles, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["roles"] = roles_field(roles)


class StaffForm(BaseUserCreationForm):
    roles = roles_field(STAFF_ROLES)


class RuleForm(forms.Form):
    """The numbers of one rule. cde.services checks them."""

    active = forms.BooleanField(label="This rule is on", required=False)

    def __init__(self, *args, rule, numbers, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["active"].initial = rule.active
        self.names = [number.name for number in numbers]
        for number in numbers:
            self.fields[number.name] = forms.CharField(
                label=number.label,
                initial=number.value,
                max_length=20,
                widget=forms.TextInput(attrs={"inputmode": "decimal"}),
            )
        self.fields["note"] = forms.CharField(label="Why is this needed?", max_length=500)

    def numbers(self):
        return {name: self.cleaned_data[name] for name in self.names}

    def show(self, error: DomainError):
        self.add_error(error.field if error.field in self.fields else None, error.message)


class TryForm(forms.Form):
    person = forms.ChoiceField(label="Demo borrower")
    scenario = forms.ChoiceField(label="Scenario")
    amount = forms.DecimalField(
        label="Amount (NPR), empty for what they ask for",
        min_value=1,
        max_value=10_000_000,
        decimal_places=2,
        required=False,
    )
    term_months = forms.IntegerField(
        label="Months, empty for what they ask for", min_value=1, max_value=60, required=False
    )

    def __init__(self, *args, people, scenarios, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["person"].choices = people
        self.fields["scenario"].choices = scenarios


MODE_LABELS = {"WHEN_NEEDED": "Only when needed", "ALWAYS": "Always"}


class BalanceForm(forms.Form):
    amount = forms.DecimalField(
        label="New balance (NPR)",
        min_value=0,
        max_digits=14,
        decimal_places=2,
        widget=forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off"}),
    )


class BalanceForAllForm(BalanceForm):
    sure = forms.BooleanField(label="Yes, for every user. This replaces what each of them has now")


class SettingsForm(forms.Form):
    """One text box per setting. core.services checks the values."""

    def __init__(self, *args, values, **kwargs):
        super().__init__(*args, **kwargs)
        self.keys = {}
        self.sections = {}
        for key, spec in BASE_FIELDS.items():
            self._add("", key, spec, values[""][key], spec.group)
        for scenario, items in values.items():
            if scenario:
                for key, spec in SCENARIO_FIELDS.items():
                    self._add(scenario, key, spec, items[key], f"Only in: {items['label']}")

    def _add(self, scenario, key, spec, value, section):
        if key in FIXED:
            return
        name = f"{scenario}.{key}" if scenario else key
        unit = {"money": " (NPR)", "percent": " (%)"}.get(spec.kind, "")
        if spec.kind == "mode":
            choices = [(mode, MODE_LABELS[mode]) for mode in APPROVAL_MODES]
            field = forms.ChoiceField(label=spec.label, choices=choices)
        else:
            field = forms.CharField(
                label=spec.label + unit,
                widget=forms.TextInput(attrs={"inputmode": "decimal"}),
            )
        field.initial = value
        self.fields[name] = field
        self.keys[name] = (scenario, key)
        self.sections.setdefault(section, []).append(name)

    def groups(self):
        """(title, fields) for the page."""
        return [(title, [self[name] for name in names]) for title, names in self.sections.items()]

    def changes(self):
        return {self.keys[name]: value for name, value in self.cleaned_data.items()}

    def show(self, error: DomainError):
        self.add_error(error.field if error.field in self.fields else None, error.message)


class ApproveForm(forms.Form):
    """Only turns the text into an amount. The service checks everything else."""

    amount = forms.DecimalField(max_digits=14, decimal_places=2)
    reason = forms.CharField(required=False)


class LossForm(forms.Form):
    """The loss that the second person saw on the page."""

    amount = forms.DecimalField(max_digits=14, decimal_places=2)
