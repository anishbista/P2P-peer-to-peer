from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils.formats import date_format
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET, require_POST

from registration import services as registration
from registration.exceptions import RegistrationError
from registration.models import Application

from . import services
from .forms import SECTION_FORMS, LoginForm, PersonalForm, PhoneForm

staff_only = user_passes_test(
    lambda user: user.is_active and user.is_staff, login_url="portal:login"
)

SECTION_TITLES = {
    "personal": ("Personal details", "person"),
    "nid": ("National ID", "badge"),
    "income": ("Work and income", "work"),
    "tds": ("Last year's TDS", "receipt"),
}
PHOTO_TITLES = {"nid": "National ID (front)", "face": "Selfie", "tds": "TDS certificate"}


class LoginView(DjangoLoginView):
    template_name = "portal/login.html"
    authentication_form = LoginForm
    next_page = "portal:users"


def _find(pk) -> Application:
    application = services.get_user(pk)
    if application is None:
        raise Http404
    return application


def _attempt(request, action, success: str) -> bool:
    """Run one service call and tell the admin how it went."""
    try:
        action()
    except RegistrationError as error:
        messages.error(request, error.message)
        return False
    messages.success(request, success)
    return True


@staff_only
@require_GET
def users(request):
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if status not in Application.Status.values:
        status = ""
    counts = services.count_by_status()
    page = Paginator(services.list_users(search=search, status=status), 20).get_page(
        request.GET.get("page")
    )
    context = {
        "page": page,
        "search": search,
        "status": status,
        "total": sum(counts.values()),
        "counts": counts,
    }
    return render(request, "portal/users.html", context)


def _rows(form_class, record):
    """(label, value) pairs for showing a saved section."""
    for name, field in form_class(instance=record).fields.items():
        display = getattr(record, f"get_{name}_display", None)
        value = display() if display else getattr(record, name)
        if isinstance(value, Decimal):
            value = f"NPR {value:,.2f}"
        elif isinstance(value, date):
            value = date_format(value, "j M Y")
        yield field.label.removesuffix(" (NPR)"), value


@staff_only
@require_GET
def user_detail(request, pk):
    application = _find(pk)
    sections = []
    for key, (title, icon) in SECTION_TITLES.items():
        record = getattr(application, key, None)
        sections.append(
            {
                "key": key,
                "title": title,
                "icon": icon,
                "rows": list(_rows(SECTION_FORMS[key], record)) if record else [],
                "can_edit": services.can_edit(application, key),
                "skipped": key == "tds" and application.tds_skipped,
            }
        )
    photos = [
        (kind, title)
        for kind, title in PHOTO_TITLES.items()
        if services.get_photo(application, kind)
    ]
    context = {"application": application, "sections": sections, "photos": photos}
    return render(request, "portal/user_detail.html", context)


@staff_only
@require_GET
@cache_control(private=True, no_store=True)
def photo(request, pk, kind):
    """The only place KYC photos are served: to signed-in staff, never cached."""
    file = services.get_photo(_find(pk), kind) if kind in services.PHOTOS else None
    if not file or not file.storage.exists(file.name):
        raise Http404
    return FileResponse(file.open("rb"))


@staff_only
def user_create(request):
    phone_form = PhoneForm(request.POST or None)
    form = PersonalForm(request.POST or None)
    if request.method == "POST" and all([phone_form.is_valid(), form.is_valid()]):
        try:
            application = services.create_user(**phone_form.cleaned_data, **form.cleaned_data)
        except RegistrationError as error:
            phone_form.add_error(None, error.message)
        else:
            messages.success(
                request, "User added. They can now sign in on the app with an SMS code."
            )
            return redirect("portal:user", application.pk)
    context = {"title": "Add user", "icon": "add", "forms": [phone_form, form]}
    return render(request, "portal/user_form.html", context)


@staff_only
def user_edit(request, pk, section):
    application = _find(pk)
    if section == "phone":
        title, icon = "Mobile number", "phone"
        form = PhoneForm(request.POST or None, initial={"phone": application.user.username})
        save = services.change_phone
    elif section in SECTION_FORMS and services.can_edit(application, section):
        title, icon = SECTION_TITLES[section]
        form = SECTION_FORMS[section](
            request.POST or None, instance=getattr(application, section, None)
        )

        def save(application, **details):
            services.save_section(application, section, **details)
    else:
        raise Http404
    if request.method == "POST" and form.is_valid():
        try:
            save(application, **form.cleaned_data)
        except RegistrationError as error:
            form.add_error(None, error.message)
        else:
            messages.success(request, f"{title} saved.")
            return redirect("portal:user", pk)
    context = {
        "title": f"Edit {title[0].lower() + title[1:]}" if section != "nid" else "Edit National ID",
        "icon": icon,
        "forms": [form],
        "application": application,
    }
    return render(request, "portal/user_form.html", context)


@staff_only
@require_POST
def user_approve(request, pk):
    _find(pk)
    _attempt(
        request,
        lambda: registration.approve(pk, reviewer=request.user),
        "Approved. The user can now create a password in the app.",
    )
    return redirect("portal:user", pk)


@staff_only
@require_POST
def user_reject(request, pk):
    _find(pk)
    reason = request.POST.get("reason", "")[:500]
    _attempt(
        request,
        lambda: registration.reject(pk, reviewer=request.user, reason=reason),
        "Rejected. The user will see your reason in the app.",
    )
    return redirect("portal:user", pk)


@staff_only
@require_POST
def user_set_active(request, pk):
    active = request.POST.get("active") == "1"
    services.set_active(_find(pk), active=active)
    messages.success(request, "User activated." if active else "User deactivated and signed out.")
    return redirect("portal:user", pk)


@staff_only
def user_delete(request, pk):
    application = _find(pk)
    if request.method == "POST":
        services.delete_user(application)
        messages.success(request, "User deleted.")
        return redirect("portal:users")
    return render(request, "portal/user_delete.html", {"application": application})
