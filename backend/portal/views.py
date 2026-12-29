from datetime import date
from decimal import Decimal
from functools import wraps
from io import BytesIO

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.formats import date_format
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET, require_POST

from agreements import services as agreements
from cde import services as cde
from cde.rules import FACTS, numbers_of, uses_setting
from complaints import services as complaint_box
from complaints.models import Complaint
from core import looks
from core import services as core
from core.exceptions import DomainError, NotAllowed
from core.models import APP_ROLES, STAFF_ROLES
from core.services import may_open
from demo import helpers as demo_helpers
from demo import services as demo_tools
from demo import showcase
from integrations import services as integrations
from los import services as los
from market import services as market
from money import overview
from money import services as money
from money.models import MoneyMove
from payment_accounts import services as payment_accounts
from recovery import services as recovery
from registration import services as registration
from registration.models import Application
from reports import exports
from reports import services as reports

from . import charts, services
from . import search as finder
from .forms import (
    SECTION_FORMS,
    ApproveForm,
    BalanceForAllForm,
    BalanceForm,
    LoginForm,
    LossForm,
    PersonalForm,
    PhoneForm,
    RolesForm,
    RuleForm,
    SettingsForm,
    StaffForm,
    TryForm,
)

# Any staff member. The view itself checks the role.
staff_only = user_passes_test(
    lambda user: user.is_active and user.is_staff, login_url="portal:login"
)


def page_for(page: str):
    """Only staff whose role may open `page`. Others: the login page, or "no access"."""

    def decorate(view):
        @wraps(view)
        def checked(request, *args, **kwargs):
            if not may_open(request.user, page):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return staff_only(checked)

    return decorate


user_page, settings_page = page_for("users"), page_for("settings")
requests_page = page_for("requests")
audit_page, staff_page = page_for("audit"), page_for("staff")
mifos_page, escrow_page = page_for("mifos"), page_for("escrow")
demo_page, late_page = page_for("demo"), page_for("late")
balance_page = page_for("balances")
rules_page = page_for("rules")
dashboard_page, check_page = page_for("dashboard"), page_for("check")
complaints_page = page_for("complaints")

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
    next_page = "portal:home"


@require_POST
def look(request):
    """Change the look of this browser, and stay on the same page."""
    page = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(page, allowed_hosts={request.get_host()}):
        page = "portal:home"
    response = redirect(page)
    if (chosen := request.POST.get("look")) in looks.LOOKS:
        response.set_cookie(
            looks.COOKIE, chosen, max_age=looks.A_YEAR, samesite="Lax", secure=request.is_secure()
        )
    return response


@login_required(login_url="portal:login")
def home(request):
    """The first page this person may open."""
    if not request.user.is_staff:
        return redirect("portal:login")
    menu = core.staff_menu(request.user)
    return redirect(f"portal:{menu[0]}") if menu else render(request, "portal/no_pages.html")


@staff_only
@require_GET
def search(request):
    if not finder.can_search(request.user):
        raise PermissionDenied
    text = request.GET.get("q", "").strip()[:100]
    found = finder.find(request.user, text)
    context = {
        "search_text": text,
        "found": found,
        "shortest": finder.SHORTEST,
        "count": sum(len(part.items) for part in found.values()),
    }
    return render(request, "portal/search.html", context)


@dashboard_page
@require_GET
def dashboard(request):
    may_see_requests = may_open(request.user, "requests")
    context = {
        **charts.dashboard(request.GET, may_see_requests=may_see_requests),
        "check": reports.last_check(),
        "may_check": may_open(request.user, "check"),
        "may_export": may_open(request.user, exports.PAGES["loans"]),
    }
    return render(request, "portal/dashboard.html", context)


@check_page
@require_GET
def check(request):
    page = Paginator(reports.checks_done(), 20).get_page(request.GET.get("page"))
    context = {"last": reports.last_check(), "page": page}
    return render(request, "portal/check.html", context)


@check_page
@require_POST
def check_run(request):
    reports.run_check(actor=request.user)
    return redirect("portal:check")


@staff_only
@require_POST
def export(request, what):
    """A POST, because the audit log keeps who took a file."""
    if what not in exports.PAGES:
        raise Http404
    try:
        name, lines = exports.export(
            what, actor=request.user, status=request.POST.get("status", "")
        )
    except NotAllowed:
        raise PermissionDenied from None
    response = StreamingHttpResponse(lines, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    response["Cache-Control"] = "no-store"
    return response


@complaints_page
@require_GET
def complaints(request):
    status = request.GET.get("status", "")
    if status not in Complaint.Status.values:
        status = Complaint.Status.OPEN
    page = Paginator(complaint_box.listed(status), 20).get_page(request.GET.get("page"))
    context = {
        "status": status,
        "counts": {name: complaint_box.listed(name).count() for name in Complaint.Status.values},
        "page": page,
        "rows": [(item, complaint_box.days_left(item)) for item in page],
    }
    return render(request, "portal/complaints.html", context)


def _find_complaint(pk) -> Complaint:
    found = complaint_box.find(pk)
    if found is None:
        raise Http404
    return found


@complaints_page
@require_GET
def complaint(request, pk):
    item = _find_complaint(pk)
    context = {
        "item": item,
        "days_left": complaint_box.days_left(item),
        "longest": complaint_box.TEXT_LENGTH,
    }
    return render(request, "portal/complaint.html", context)


@complaints_page
@require_POST
def complaint_answer(request, pk):
    item, text = _find_complaint(pk), request.POST.get("text", "")
    done = _attempt(
        request,
        lambda: complaint_box.answer(item, text=text, actor=request.user),
        "Answered. The user gets a message in the app.",
    )
    return redirect("portal:complaints") if done else redirect("portal:complaint", pk)


def _find(pk) -> Application:
    application = services.get_user(pk)
    if application is None:
        raise Http404
    return application


def _attempt(request, action, success: str) -> bool:
    """Run one service call and tell the admin how it went."""
    try:
        action()
    except DomainError as error:
        messages.error(request, error.message)
        return False
    messages.success(request, success)
    return True


@user_page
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


@user_page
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
    context = {
        "application": application,
        "sections": sections,
        "photos": photos,
        "roles": sorted(core.roles_of(application.user)),
        "customer": integrations.customer_state(application.user_id),
        "payment_account": payment_accounts.account_of(application.user),
        "can_set_roles": application.status == Application.Status.APPROVED
        and may_open(request.user, "staff"),
    }
    return render(request, "portal/user_detail.html", context)


@user_page
@require_GET
@cache_control(private=True, no_store=True)
def photo(request, pk, kind):
    """The only place KYC photos are served: to signed-in staff, never cached."""
    file = services.get_photo(_find(pk), kind) if kind in services.PHOTOS else None
    if not file or not file.storage.exists(file.name):
        raise Http404
    return FileResponse(file.open("rb"))


@user_page
def user_create(request):
    phone_form = PhoneForm(request.POST or None)
    form = PersonalForm(request.POST or None)
    if request.method == "POST" and all([phone_form.is_valid(), form.is_valid()]):
        try:
            application = services.create_user(
                actor=request.user, **phone_form.cleaned_data, **form.cleaned_data
            )
        except DomainError as error:
            phone_form.add_error(None, error.message)
        else:
            messages.success(
                request, "User added. They can now sign in on the app with an SMS code."
            )
            return redirect("portal:user", application.pk)
    context = {"title": "Add user", "icon": "add", "forms": [phone_form, form]}
    return render(request, "portal/user_form.html", context)


@user_page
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
            save(application, actor=request.user, **form.cleaned_data)
        except DomainError as error:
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


@user_page
@require_POST
def user_approve(request, pk):
    _find(pk)
    _attempt(
        request,
        lambda: registration.approve(pk, reviewer=request.user),
        "Approved. The user can now create a password in the app.",
    )
    return redirect("portal:user", pk)


@user_page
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


@user_page
@require_POST
def user_set_active(request, pk):
    active = request.POST.get("active") == "1"
    services.set_active(_find(pk), actor=request.user, active=active)
    messages.success(request, "User activated." if active else "User deactivated and signed out.")
    return redirect("portal:user", pk)


@user_page
def user_delete(request, pk):
    application = _find(pk)
    if request.method == "POST":
        deleted = _attempt(
            request,
            lambda: services.delete_user(application, actor=request.user),
            "User deleted.",
        )
        return redirect("portal:users") if deleted else redirect("portal:user", pk)
    return render(request, "portal/user_delete.html", {"application": application})


# --- Borrow and lend requests that need a person ---


@requests_page
@require_GET
def requests_waiting(request):
    tabs = {"IN_REVIEW": los.waiting(), "NEEDS_INFO": los.waiting("NEEDS_INFO")}
    status = request.GET.get("status", "")
    if status not in tabs:
        status = "IN_REVIEW"
    context = {
        "status": status,
        "counts": {name: len(rows) for name, rows in tabs.items()},
        "page": Paginator(tabs[status], 20).get_page(request.GET.get("page")),
    }
    return render(request, "portal/requests.html", context)


def _find_request(kind, pk):
    found = los.find_request(kind, pk)
    if found is None:
        raise Http404
    return found


@requests_page
@require_GET
def request_detail(request, kind, pk):
    """Leaves out what may never count: gender, marital status and home district."""
    item = _find_request(kind, pk)
    context = {
        "item": item,
        "application": registration.get_application(item.user),
        "history": item.history.all(),
        "questions": item.questions.prefetch_related("documents"),
        "reason_length": los.REASON_LENGTH,
        "pledges": market.pledges_about(item),
        "listing": getattr(item, "listing", None) if kind == "borrow" else None,
    }
    if context["listing"]:
        context["pledged"] = market.pledged(context["listing"])
        context["signing"] = agreements.agreement_of(item)
    if item.status == "IN_REVIEW":
        may = los.approval_for(item)
        context |= {
            "may": may,
            # As a browser wants it in a number field: no commas.
            "lowest": f"{may.lowest:.2f}",
            "highest": f"{may.highest:.2f}",
            "is_mine": item.user_id == request.user.pk,
        }
    if kind == "lend":
        context["checks"] = [(check, los.LEND_CHECKS[check["code"]]) for check in item.checks]
    elif item.decision:
        context["groups"] = _by_group(cde.explained(item.decision))
    return render(request, "portal/request_detail.html", context)


@requests_page
@require_GET
@cache_control(private=True, no_store=True)
def agreement_file(request, pk):
    """The PDF of a loan. Every opening goes in the audit log."""
    content = agreements.open_for_staff(pk, actor=request.user)
    if content is None:
        raise Http404
    return FileResponse(
        BytesIO(content), filename=f"agreement-{pk}.pdf", content_type="application/pdf"
    )


def _decide(request, kind, pk, action, success):
    """One of the staff actions. Back to the list, or to the request when it was refused."""
    item = _find_request(kind, pk)
    done = _attempt(request, lambda: action(item), success)
    return redirect("portal:requests") if done else redirect("portal:request", kind, pk)


@requests_page
@require_POST
def request_approve(request, kind, pk):
    form = ApproveForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Enter an amount with at most 2 decimals.")
        return redirect("portal:request", kind, pk)
    return _decide(
        request,
        kind,
        pk,
        lambda item: los.approve(item, **form.cleaned_data, actor=request.user),
        "Approved. The user gets a message in the app.",
    )


@requests_page
@require_POST
def request_ask(request, kind, pk):
    return _decide(
        request,
        kind,
        pk,
        lambda item: los.ask_question(item, text=request.POST.get("text", ""), actor=request.user),
        "Question sent. The request comes back here when the user answers.",
    )


@requests_page
@require_POST
def request_decline(request, kind, pk):
    return _decide(
        request,
        kind,
        pk,
        lambda item: los.decline(item, reason=request.POST.get("reason", ""), actor=request.user),
        "Declined. The user sees your reason in the app.",
    )


@requests_page
@require_POST
def request_again(request, kind, pk):
    if kind != "borrow":
        raise Http404
    item = _find_request(kind, pk)
    _attempt(
        request,
        lambda: los.run_again(item, actor=request.user),
        "The credit check ran again. Look at the new results.",
    )
    return redirect("portal:request", kind, pk)


@requests_page
@require_GET
@cache_control(private=True, no_store=True)
def request_file(request, pk):
    """The only place added files are served. Every opening goes in the audit log."""
    document = los.open_document(pk, actor=request.user)
    if document is None or not document.file.storage.exists(document.file.name):
        raise Http404
    kind = document.kind
    return FileResponse(
        document.file.open("rb"),
        # A PDF can hold scripts, so it does not open inside our own site.
        as_attachment=kind == "PDF",
        filename=f"file-{pk}.{kind.lower()}",
        content_type="application/pdf" if kind == "PDF" else f"image/{kind.lower()}",
    )


@staff_page
def user_roles(request, pk):
    application = _find(pk)
    if application.status != Application.Status.APPROVED:
        raise Http404
    return _edit_roles(
        request,
        application.user,
        roles=APP_ROLES,
        title="Borrower and lender roles",
        done=redirect("portal:user", pk),
        application=application,
    )


@staff_page
@require_GET
def staff(request):
    people = [(person, sorted(core.roles_of(person))) for person in services.list_staff()]
    return render(request, "portal/staff.html", {"people": people})


@staff_page
def staff_create(request):
    form = StaffForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        services.create_staff(
            actor=request.user,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password1"],
            roles=form.cleaned_data["roles"],
        )
        messages.success(request, "Staff account added.")
        return redirect("portal:staff")
    context = {"title": "Add staff", "icon": "add", "forms": [form], "back": "portal:staff"}
    return render(request, "portal/user_form.html", context)


@staff_page
def staff_roles(request, pk):
    person = get_object_or_404(get_user_model(), pk=pk, is_staff=True)
    return _edit_roles(
        request,
        person,
        roles=STAFF_ROLES,
        title=f"Roles of {person.username}",
        done=redirect("portal:staff"),
        back="portal:staff",
    )


def _edit_roles(request, user, *, roles, title, done, **context):
    now = list(user.groups.values_list("name", flat=True))
    form = RolesForm(request.POST or None, roles=roles, initial={"roles": now})
    if request.method == "POST" and form.is_valid():
        try:
            core.set_roles(user, form.cleaned_data["roles"], actor=request.user)
        except DomainError as error:
            form.add_error(None, error.message)
        else:
            messages.success(request, "Roles saved.")
            return done
    context |= {"title": title, "icon": "manage_accounts", "forms": [form]}
    return render(request, "portal/user_form.html", context)


@settings_page
def settings(request):
    values = core.all_settings()
    form = SettingsForm(request.POST or None, values=values)
    if request.method == "POST" and form.is_valid():
        try:
            changed = core.update_settings(form.changes(), actor=request.user)
        except DomainError as error:
            form.show(error)
        else:
            messages.success(request, f"{changed} changed." if changed else "Nothing was changed.")
            return redirect("portal:settings")
    active = values[""][core.ACTIVE_SCENARIO]
    scenarios = [(name, items["label"]) for name, items in values.items() if name]
    context = {"form": form, "active": active, "scenarios": scenarios}
    return render(request, "portal/settings.html", context)


@settings_page
@require_POST
def scenario(request):
    _attempt(
        request,
        lambda: core.switch_scenario(request.POST.get("scenario", ""), actor=request.user),
        "Scenario saved. It applies to everyone now.",
    )
    return redirect("portal:settings")


RULE_GROUPS = [
    ("STOP", "Stop rules: one failure means no"),
    ("REVIEW", "Review rules: one failure means staff decide"),
    ("POINTS", "Points rules: up to 100 points"),
]


def _by_group(rows):
    """(title, rows) for each group. Each row has its rule first."""

    def group(rule):
        return rule["group"] if isinstance(rule, dict) else rule.group

    return [
        (key, title, [row for row in rows if group(row[0]) == key]) for key, title in RULE_GROUPS
    ]


@rules_page
@require_GET
def rules(request):
    current, limits = cde.active_rules(), core.platform_settings()
    rows = cde.described(current, limits)
    context = {
        "current": current,
        "limits": limits,
        "active": sum(rule.active for rule, _ in rows),
        "groups": _by_group(rows),
        "waiting": cde.waiting_change(),
        "history": Paginator(cde.rule_history(), 20).get_page(request.GET.get("page")),
        "can_try": may_open(request.user, "demo"),
    }
    return render(request, "portal/rules.html", context)


@rules_page
@require_GET
def rules_version(request, version):
    rule_set = cde.find_version(version)
    if rule_set is None:
        raise Http404
    groups = _by_group(cde.described(rule_set, core.platform_settings()))
    return render(request, "portal/rules_version.html", {"rule_set": rule_set, "groups": groups})


@rules_page
def rules_change(request, code):
    limits = core.platform_settings()
    found = [row for row in cde.described(cde.active_rules(), limits) if row[0].code == code]
    if not found:
        raise Http404
    [(rule, words)] = found
    form = RuleForm(request.POST or None, rule=rule, numbers=numbers_of(rule))
    if request.method == "POST" and form.is_valid():
        try:
            change = cde.ask_change(
                code,
                active=form.cleaned_data["active"],
                numbers=form.numbers(),
                note=form.cleaned_data["note"],
                actor=request.user,
            )
        except DomainError as error:
            form.show(error)
        else:
            messages.success(request, "Saved. Another Admin must approve it before it applies.")
            return redirect("portal:rules-request", change.pk)
    context = {
        "rule": rule,
        "words": words,
        "fact": FACTS[rule.field],
        "uses_setting": uses_setting(rule),
        "form": form,
        "waiting": cde.waiting_change(),
    }
    return render(request, "portal/rules_change.html", context)


@rules_page
@require_GET
def rules_request(request, pk):
    change = cde.waiting_change()
    if change is None or change.pk != pk:
        messages.error(request, "This change was already decided.")
        return redirect("portal:rules")
    context = {"change": change, "is_mine": change.asked_by_id == request.user.pk}
    if may_open(request.user, "demo"):
        trials = [trial for _, trial in demo_tools.borrowers()]
        context["tried"] = len(trials)
        try:
            context["rows"] = cde.compare_on(trials, cde.active_rules(), change)
        except DomainError as error:
            context["problem"] = error.message
    return render(request, "portal/rules_request.html", context)


@rules_page
@require_POST
def rules_approve(request, pk):
    done = _attempt(
        request,
        lambda: cde.approve_change(pk, actor=request.user),
        "Approved. New decisions use the new rules. Decisions already made stay as they are.",
    )
    return redirect("portal:rules") if done else redirect("portal:rules-request", pk)


@rules_page
@require_POST
def rules_reject(request, pk):
    done = _attempt(
        request,
        lambda: cde.reject_change(pk, reason=request.POST.get("reason", ""), actor=request.user),
        "The change was rejected. The rules stay as they are.",
    )
    return redirect("portal:rules") if done else redirect("portal:rules-request", pk)


@rules_page
@require_GET
def rules_try(request):
    if not may_open(request.user, "demo"):
        raise PermissionDenied
    trials = dict(demo_tools.borrowers())
    form = TryForm(
        request.GET if "person" in request.GET else None,
        people=[(code, trial.name) for code, trial in trials.items()],
        scenarios=cde.scenarios().items(),
        initial={"scenario": core.platform_settings()[core.ACTIVE_SCENARIO]},
    )
    context = {"form": form, "people": bool(trials)}
    if form.is_valid():
        chosen = form.cleaned_data
        trial = trials[chosen["person"]].asking(chosen["amount"], chosen["term_months"])
        rule_set, limits = cde.active_rules(), core.platform_settings(chosen["scenario"])
        try:
            facts, (result,) = cde.try_person(
                trial, scenario=chosen["scenario"], rule_sets=[rule_set]
            )
        except DomainError as error:
            context["problem"] = error.message
        else:
            words = {rule.code: words for rule, words in cde.described(rule_set, limits)}
            rows = [(rule, words[rule.code], FACTS[rule.field]) for rule in result.rules]
            context |= {
                "trial": trial,
                "facts": facts,
                "instalment": facts["application.instalment"],
                "burden": facts["application.burden_pct"],
                "result": result,
                "groups": _by_group(rows),
            }
    return render(request, "portal/rules_try.html", context)


@escrow_page
@require_GET
def escrow(request):
    status = request.GET.get("status", "")
    context = money.escrow_overview() | {
        "page": Paginator(money.moves(status), 50).get_page(request.GET.get("page")),
        "status": status,
        "statuses": [(name, f"money_{name}") for name in MoneyMove.Status.values],
    }
    return render(request, "portal/escrow.html", context)


@escrow_page
@require_POST
def escrow_retry(request, pk):
    _attempt(
        request,
        lambda: money.try_again(pk, actor=request.user),
        "The bank was asked again. The answer is in the list below.",
    )
    return redirect("portal:escrow")


@late_page
@require_GET
def late(request):
    groups = recovery.late_groups()
    chosen = next((g for g in groups if g.key == request.GET.get("group")), None)
    # Without a choice: the first group with a loan in it.
    chosen = chosen or next((g for g in groups if g.loans), groups[0])
    context = {
        "groups": groups,
        "group": chosen,
        "page": Paginator(chosen.loans, 20).get_page(request.GET.get("page")),
    }
    return render(request, "portal/late.html", context)


@late_page
@require_GET
def late_loan(request, pk):
    shown = recovery.page_of(pk)
    if shown is None:
        raise Http404
    loan = shown.late.loan
    context = {
        "shown": shown,
        "loan": loan,
        "personal": loan.borrower.registration.personal,
        "view": overview.loan_view(loan),
        "is_mine": shown.waiting and shown.waiting.asked_by_id == request.user.pk,
        "is_theirs": recovery.is_theirs(loan, request.user),
    }
    return render(request, "portal/late_loan.html", context)


def _on_late_loan(request, pk, action, success):
    _attempt(request, action, success)
    return redirect("portal:late-loan", pk)


@late_page
@require_POST
def late_ask(request, pk):
    shown = recovery.page_of(pk)
    if shown is None:
        raise Http404
    reason = request.POST.get("reason", "")
    return _on_late_loan(
        request,
        pk,
        lambda: recovery.ask_write_off(shown.late.loan, reason=reason, actor=request.user),
        "Asked. Another person must approve it. Until then nothing changes.",
    )


@late_page
@require_POST
def late_approve(request, pk, write_off):
    form = LossForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Look at the amount again.")
        return redirect("portal:late-loan", pk)
    amount = form.cleaned_data["amount"]
    return _on_late_loan(
        request,
        pk,
        lambda: recovery.approve_write_off(write_off, amount=amount, actor=request.user),
        "Written off. The borrower and the lenders get a message in the app.",
    )


@late_page
@require_POST
def late_reject(request, pk, write_off):
    reason = request.POST.get("reason", "")
    return _on_late_loan(
        request,
        pk,
        lambda: recovery.reject_write_off(write_off, reason=reason, actor=request.user),
        "Not written off. The loan stays as it is.",
    )


@mifos_page
@require_GET
def mifos(request):
    status, problem = integrations.mifos_status()
    overview = integrations.outbox_overview()
    context = overview | {
        "status": status,
        "problem": problem,
        "unsent": Paginator(overview["unsent"], 50).get_page(request.GET.get("page")),
    }
    return render(request, "portal/mifos.html", context)


@mifos_page
@require_POST
def outbox_retry(request, pk):
    _attempt(
        request,
        lambda: integrations.retry(pk, actor=request.user),
        "The change is back in line. It will be sent in a few seconds.",
    )
    return redirect("portal:mifos")


@balance_page
@require_GET
def balances(request):
    search = request.GET.get("q", "").strip()
    page = Paginator(services.list_users(search=search), 20).get_page(request.GET.get("page"))
    rows = [(row, demo_tools.balance_of(row.user)) for row in page]
    return render(request, "portal/balances.html", {"page": page, "rows": rows, "search": search})


def _balance_form(request, form, *, users, about, done, **context):
    if request.method == "POST" and form.is_valid():
        amount = form.cleaned_data["amount"]
        try:
            demo_tools.set_balance(users(), amount, actor=request.user, about=about)
        except DomainError as error:
            form.add_error("amount", error.message)
        else:
            messages.success(request, f"{done} NPR {amount:,.2f} at the bank now.")
            return redirect("portal:balances")
    return render(request, "portal/balance_form.html", {"form": form, **context})


@balance_page
def balance_set(request, pk):
    application = _find(pk)
    person, user = getattr(application, "personal", None), application.user
    name = person.full_name if person else user.username
    return _balance_form(
        request,
        BalanceForm(request.POST or None),
        users=lambda: [user],
        about=f"User {user.pk}",
        done=f"{name} has",
        title=f"Bank balance of {name}",
        now=demo_tools.balance_of(user),
    )


@balance_page
def balance_all(request):
    return _balance_form(
        request,
        BalanceForAllForm(request.POST or None),
        users=lambda: [row.user for row in services.list_users()],
        about="All users",
        done="Every user has",
        title="The same balance for everyone",
        count=services.list_users().count(),
    )


@demo_page
@require_GET
def demo(request):
    return render(
        request, "portal/demo.html", demo_tools.overview() | {"showcase": showcase.overview()}
    )


@demo_page
@require_POST
def demo_clock(request):
    month = request.POST.get("step") == "month"
    _attempt(
        request,
        lambda: demo_tools.move_clock(months=1 if month else 0, actor=request.user),
        "The date moved by a month." if month else "The date moved by a day.",
    )
    return redirect("portal:demo")


@demo_page
@require_POST
def demo_maya(request):
    _attempt(
        request,
        lambda: demo_helpers.prepare_maya(actor=request.user),
        "Maya's loan is paid out. She pays three instalments, and then stops.",
    )
    return redirect("portal:demo")


@demo_page
@require_POST
def demo_showcase(request):
    _attempt(
        request,
        lambda: showcase.ask(actor=request.user),
        "The two accounts are being made. This takes up to 6 minutes. Then load this page again.",
    )
    return redirect("portal:demo")


@demo_page
@require_POST
def demo_lenders(request):
    try:
        messages.success(request, str(demo_helpers.let_lenders_act(actor=request.user)))
    except DomainError as error:
        messages.error(request, error.message)
    return redirect("portal:demo")


@demo_page
@require_POST
def demo_failures(request):
    chosen = {name: request.POST.get(name, "") for name in demo_tools.FAILURE_CHOICES}
    _attempt(
        request,
        lambda: demo_tools.set_failures(chosen, actor=request.user),
        "Saved. It applies from now on.",
    )
    return redirect("portal:demo")


@demo_page
def demo_reset(request):
    if request.method == "POST":
        _attempt(
            request,
            lambda: demo_tools.reset_demo(actor=request.user),
            "The demo is back at the start.",
        )
        return redirect("portal:demo")
    return render(request, "portal/demo_reset.html", demo_tools.overview())


@audit_page
@require_GET
def audit(request):
    search = request.GET.get("q", "").strip()
    action = request.GET.get("action", "")
    entries = core.list_audit(search=search, action=action)
    context = {
        "page": Paginator(entries, 50).get_page(request.GET.get("page")),
        "search": search,
        "action": action,
        "actions": core.audit_actions(),
    }
    return render(request, "portal/audit.html", context)
