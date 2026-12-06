import csv
from datetime import date, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce, NullIf
from django.forms import modelformset_factory
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy
from django.views.decorators.http import require_POST

from .forms import (
    OperationVendorEvaluationForm,
    PurchaseOrderForm,
    TaskRequestCycleForm,
    TaskRequestForm,
    VendorActivityForm,
    VendorAgentForm,
    VendorContactForm,
    VendorForm,
)
from .models import (
    Activity,
    CapitalCurrency,
    CertifiedStatus,
    Country,
    Currency,
    DataRegistrar,
    ExecutionMethod,
    FileAdministration,
    FreeZone,
    OperationVendor,
    OriginCountry,
    OriginType,
    PurchaseOrder,
    Region,
    RegistrationCapacity,
    RegistrationKind,
    RegistrationStatus,
    StaffMember,
    TaskRequest,
    Vendor,
    VendorActivity,
    VendorAgent,
    VendorCategory,
    VendorContact,
    VendorClass,
    VendorListPreset,
    VendorType,
)

OPEN_STATUSES = [
    PurchaseOrder.Status.DRAFT,
    PurchaseOrder.Status.SUBMITTED,
    PurchaseOrder.Status.APPROVED,
]


@login_required
def dashboard(request):
    orders = PurchaseOrder.objects.all()
    total_orders = orders.count()
    open_orders = orders.filter(status__in=OPEN_STATUSES)
    open_count = open_orders.count()
    committed = open_orders.aggregate(total=Sum("amount"))["total"] or 0

    counts = {
        row["status"]: row["count"]
        for row in orders.values("status").annotate(count=Count("id"))
    }
    max_count = max(counts.values(), default=0)
    status_rows = [
        {
            "label": label,
            "count": counts.get(value, 0),
            "pct": round(counts.get(value, 0) / max_count * 100) if max_count else 0,
        }
        for value, label in PurchaseOrder.Status.choices
    ]

    operations = TaskRequest.objects.all()
    total_operations = operations.count()
    open_operations = operations.filter(state=TaskRequest.State.OPEN).count()
    open_ops_pct = (
        round(open_operations / total_operations * 100) if total_operations else 0
    )

    soon = date.today() + timedelta(days=30)
    expiring_docs = Vendor.objects.filter(
        Q(trade_register_expiry__lte=soon)
        | Q(tax_card_expiry__lte=soon)
        | Q(vat_expiry__lte=soon)
    ).count()

    context = {
        "total_orders": total_orders,
        "open_count": open_count,
        "open_pct": round(open_count / total_orders * 100) if total_orders else 0,
        "received_orders": counts.get(PurchaseOrder.Status.RECEIVED, 0),
        "committed": committed,
        "vendor_count": Vendor.objects.count(),
        "registered_vendors": Vendor.objects.filter(
            registration_status__name="مسجل"
        ).count(),
        "expiring_docs": expiring_docs,
        "total_operations": total_operations,
        "open_operations": open_operations,
        "open_ops_pct": open_ops_pct,
        "awaiting_count": counts.get(PurchaseOrder.Status.SUBMITTED, 0),
        "status_rows": status_rows,
        "recent_orders": orders.select_related("vendor", "currency")[:5],
        "recent_operations": operations.select_related(
            "requesting_entity", "file_administration"
        ).order_by("-received_date", "-id")[:5],
    }
    return render(request, "purchasing/dashboard.html", context)


def _vendor_sort_key():
    """Sort key for the vendor list: display name first, then supplier id."""
    return Coalesce(
        NullIf("name_ar", Value("")),
        NullIf("name_en", Value("")),
        "supplier_id",
    )


def _apply_vendor_filters(vendors, params):
    """Apply the search box and the list filters to a vendor queryset."""
    query = (params.get("q") or "").strip()
    if query:
        vendors = vendors.filter(
            Q(supplier_id__icontains=query)
            | Q(name_ar__icontains=query)
            | Q(name_en__icontains=query)
            | Q(phone__icontains=query)
            | Q(phone_2__icontains=query)
            | Q(mobile__icontains=query)
            | Q(mobile_2__icontains=query)
            | Q(email__icontains=query)
            | Q(activities__activity__name_ar__icontains=query)
            | Q(activities__activity__name_en__icontains=query)
            | Q(activities__activity__code__icontains=query)
        ).distinct()

    type_id = (params.get("type") or "").strip()
    if type_id.isdigit():
        vendors = vendors.filter(vendor_type_id=int(type_id))

    status_id = (params.get("status") or "").strip()
    if status_id.isdigit():
        vendors = vendors.filter(registration_status_id=int(status_id))

    category_id = (params.get("category") or "").strip()
    if category_id.isdigit():
        vendors = vendors.filter(category_id=int(category_id))

    country_id = (params.get("country") or "").strip()
    if country_id.isdigit():
        vendors = vendors.filter(country_id=int(country_id))

    certified_id = (params.get("certified") or "").strip()
    if certified_id.isdigit():
        vendors = vendors.filter(certified_id=int(certified_id))

    return vendors


# Query-string keys that make up the active filter (search box + dropdowns).
FILTER_KEYS = ("q", "type", "status", "category", "country", "certified")

# Every column the list view can display.  ``key`` is what a saved preset
# stores; the label is resolved per request so the language switch works.
VENDOR_COLUMNS = (
    ("supplier_id", _lazy("كود المورد")),
    ("name", _lazy("أسم المورد")),
    ("vendor_type", _lazy("نوع الكراسة")),
    ("registration_status", _lazy("موقف التسجيل")),
    ("legacy_status", _lazy("موقف التسجيل (قديم)")),
    ("category", _lazy("الفئة")),
    ("certified", _lazy("معتمد A")),
    ("country", _lazy("البلد")),
    ("contact", _lazy("التواصل")),
    ("phone", _lazy("الهاتف")),
    ("mobile", _lazy("المحمول")),
    ("email", _lazy("E_MAIL")),
    ("address", _lazy("العنوان")),
    ("activities", _lazy("الأنشطة المسجلة")),
    ("order_count", _lazy("الأوامر")),
    ("order_total", _lazy("إجمالي التعاملات")),
)

DEFAULT_VENDOR_COLUMNS = (
    "supplier_id",
    "name",
    "registration_status",
    "country",
    "contact",
    "activities",
    "order_count",
    "order_total",
)


def _filter_query(params):
    """Query string of just the active filters (``q=..&type=..&``)."""
    clean = {
        key: params.get(key)
        for key in FILTER_KEYS
        if (params.get(key) or "").strip()
    }
    return f"{urlencode(clean)}&" if clean else ""


def _list_columns(request):
    """Column keys to display, honouring ?cols=, then ?preset=, then session."""
    known = [key for key, _label in VENDOR_COLUMNS]

    if "cols" in request.GET:
        chosen = [key for key in request.GET.getlist("cols") if key in known]
        chosen = chosen or list(DEFAULT_VENDOR_COLUMNS)
        request.session["vendor_cols"] = chosen
        request.session.pop("vendor_preset", None)
    else:
        preset_id = (request.GET.get("preset") or "").strip()
        if preset_id.isdigit():
            preset = VendorListPreset.objects.filter(
                pk=int(preset_id), user=request.user
            ).first()
            if preset is not None:
                request.session["vendor_cols"] = [
                    key for key in preset.columns if key in known
                ] or list(DEFAULT_VENDOR_COLUMNS)
                request.session["vendor_preset"] = preset.pk
        chosen = request.session.get("vendor_cols")
        if not isinstance(chosen, list):
            chosen = list(DEFAULT_VENDOR_COLUMNS)

    # Always render in the registry's order, whatever order the boxes came in.
    chosen = [key for key in known if key in chosen] or list(DEFAULT_VENDOR_COLUMNS)
    return chosen


def _list_view(request):
    """``"list"`` or ``"card"``, remembered in the session until changed."""
    mode = (request.GET.get("view") or "").strip()
    if mode in ("list", "card"):
        request.session["vendor_view"] = mode
    stored = request.session.get("vendor_view")
    return stored if stored in ("list", "card") else "list"


def _vendor_cell(vendor, key, detail_url):
    """One plain value for the list table; the template escapes it."""
    if key == "supplier_id":
        return {"text": vendor.supplier_id, "href": detail_url, "cls": "mono"}
    if key == "name":
        sub = vendor.name_en if (vendor.name_en and vendor.name_ar) else ""
        return {"text": vendor.name, "href": detail_url, "sub": sub, "cls": "name"}
    if key == "contact":
        return {"text": vendor.contact_person or vendor.email or "", "sub": vendor.mobile or vendor.phone or ""}
    if key == "certified":
        if vendor.certified and vendor.certified.is_yes:
            return {"text": "A", "pill": True, "cls": "num"}
        return {"text": vendor.certified.name if vendor.certified else ""}
    if key == "phone":
        return {"text": vendor.phone or "", "cls": "mono"}
    if key == "mobile":
        return {"text": vendor.mobile or vendor.phone or "", "cls": "mono"}
    if key == "activities":
        return {"text": str(vendor.activity_count or 0), "cls": "num"}
    if key == "order_count":
        return {"text": str(vendor.order_count or 0), "cls": "num"}
    if key == "order_total":
        return {"text": f"{(vendor.order_total or 0):,.2f}", "cls": "num money"}
    value = getattr(vendor, key, None)
    if value is None or value == "":
        return {"text": ""}
    if isinstance(value, bool):
        return {"text": _("نعم") if value else ""}
    return {"text": _fmt(value)}


def _vendor_stats():
    """Headline counts shown above the list, Access-style."""
    return {
        "total": Vendor.objects.count(),
        "registered": Vendor.objects.filter(
            registration_status__name="مسجل"
        ).count(),
        "with_activities": Vendor.objects.filter(activities__isnull=False)
        .distinct()
        .count(),
        "certified_a": Vendor.objects.filter(
            certified__name__iexact="YES"
        ).count(),
    }


@login_required
def vendor_list(request):
    query = request.GET.get("q", "").strip()

    order_totals = (
        PurchaseOrder.objects.filter(vendor=OuterRef("pk"))
        .order_by()
        .values("vendor")
        .annotate(total=Sum("amount"))
        .values("total")
    )
    order_counts = (
        PurchaseOrder.objects.filter(vendor=OuterRef("pk"))
        .order_by()
        .values("vendor")
        .annotate(count=Count("id"))
        .values("count")
    )
    activity_counts = (
        VendorActivity.objects.filter(vendor=OuterRef("pk"))
        .order_by()
        .values("vendor")
        .annotate(count=Count("activity_id", distinct=True))
        .values("count")
    )

    vendors = (
        Vendor.objects.select_related(
            "vendor_type",
            "registration_status",
            "legacy_status",
            "category",
            "certified",
            "country",
            "free_zone",
            "data_registrar",
            "capital_currency",
        )
        .annotate(
            order_total=Coalesce(Subquery(order_totals), Value(Decimal("0.00"))),
            order_count=Coalesce(Subquery(order_counts), Value(0)),
            activity_count=Coalesce(Subquery(activity_counts), Value(0)),
        )
        .annotate(sort_name=_vendor_sort_key())
        .order_by("sort_name", "pk")
    )
    vendors = _apply_vendor_filters(vendors, request.GET)

    type_id = request.GET.get("type", "").strip()
    status_id = request.GET.get("status", "").strip()
    category_id = request.GET.get("category", "").strip()
    country_id = request.GET.get("country", "").strip()
    certified_id = request.GET.get("certified", "").strip()
    filter_query = _filter_query(request.GET)
    view_mode = _list_view(request)
    chosen = _list_columns(request)

    preset_id = request.session.get("vendor_preset")
    active_preset = (
        VendorListPreset.objects.filter(pk=preset_id, user=request.user).first()
        if preset_id
        else None
    )

    paginator = Paginator(vendors, 52)
    page = paginator.get_page(request.GET.get("page"))

    column_defs = [
        {"key": key, "label": label}
        for key, label in VENDOR_COLUMNS
        if key in chosen
    ]

    rows = []
    cards = []
    for vendor in page:
        detail_url = reverse("purchasing:vendor_detail", args=[vendor.pk])
        if filter_query:
            detail_url = f"{detail_url}?{filter_query}"
        cells = []
        for column in column_defs:
            cell = _vendor_cell(vendor, column["key"], detail_url)
            cell["key"] = column["key"]
            cell["label"] = column["label"]
            cells.append(cell)
        rows.append({"vendor": vendor, "detail": detail_url, "cells": cells})
        cards.append(
            {
                "vendor": vendor,
                "detail": detail_url,
                "activity_count": vendor.activity_count or 0,
                "order_count": vendor.order_count or 0,
                "order_total": vendor.order_total or 0,
            }
        )

    return render(
        request,
        "purchasing/vendor_list.html",
        {
            "vendors": page,
            "page_obj": page,
            "paginator": paginator,
            "query": query,
            "filter_query": filter_query,
            "types": VendorType.objects.all(),
            "statuses": RegistrationStatus.objects.all(),
            "categories": VendorCategory.objects.all(),
            "countries": Country.objects.all(),
            "certified_statuses": CertifiedStatus.objects.all(),
            "type_id": type_id,
            "status_id": status_id,
            "category_id": category_id,
            "country_id": country_id,
            "certified_id": certified_id,
            "year": date.today().year,
            "total_vendors": Vendor.objects.count(),
            "view_mode": view_mode,
            "columns": column_defs,
            "all_columns": [
                {"key": key, "label": label, "checked": key in chosen}
                for key, label in VENDOR_COLUMNS
            ],
            "rows": rows,
            "cards": cards,
            "stats": _vendor_stats(),
            "presets": VendorListPreset.objects.filter(user=request.user),
            "active_preset": active_preset,
        },
    )


@login_required
@require_POST
def vendor_preset_save(request):
    """Store the current column selection under a name for this user."""
    known = {key for key, _label in VENDOR_COLUMNS}
    name = (request.POST.get("name") or "").strip()
    columns = [key for key in request.POST.getlist("columns") if key in known]
    filters = {
        key: request.POST.get(key, "")
        for key in FILTER_KEYS
        if (request.POST.get(key) or "").strip()
    }
    suffix = f"?{urlencode(filters)}" if filters else ""

    if not name:
        messages.error(request, _("اكتب اسمًا للتصفية."))
    elif not columns:
        messages.error(request, _("اختر عمودًا واحدًا على الأقل."))
    else:
        VendorListPreset.objects.update_or_create(
            user=request.user, name=name, defaults={"columns": columns}
        )
        request.session["vendor_cols"] = columns
        request.session.pop("vendor_preset", None)
        messages.success(request, _("تم حفظ التصفية «{}».").format(name))

    return redirect(reverse("purchasing:vendor_list") + suffix)


@login_required
@require_POST
def vendor_preset_delete(request):
    """Remove one of the user's own saved column presets."""
    raw = (request.POST.get("preset_id") or "").strip()
    filters = {
        key: request.POST.get(key, "")
        for key in FILTER_KEYS
        if (request.POST.get(key) or "").strip()
    }
    suffix = f"?{urlencode(filters)}" if filters else ""
    if raw.isdigit():
        preset = get_object_or_404(
            VendorListPreset, pk=int(raw), user=request.user
        )
        if request.session.get("vendor_preset") == preset.pk:
            request.session.pop("vendor_preset", None)
        preset.delete()
        messages.success(request, _("تم حذف التصفية."))
    return redirect(reverse("purchasing:vendor_list") + suffix)


def _fmt(value):
    if value in (None, ""):
        return ""
    if isinstance(value, Decimal):
        return f"{value:,.2f}"
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def _display(value, fallback="—"):
    """Human readable value for a model instance / scalar."""
    if value in (None, ""):
        return fallback
    name = getattr(value, "name", None)
    return name or str(value) or fallback


def _yes_no(value):
    return _("نعم") if value else _("لا")


def _supplier_header_cards(vendor):
    """Headline cards shown on the supplier header (details, edit and create).

    These are the supplier's key identity fields requested for the header:
    booklet no., registration status/type, supplier code, Arabic name,
    local/foreign registration, agent and committee number.
    """
    if vendor is None:
        return [
            {"label": _("كود المورد"), "value": "—", "sub": ""},
            {"label": _("أسم المورد / عربى"), "value": "—", "sub": ""},
            {"label": _("نوع الكراسة"), "value": "—", "sub": ""},
            {"label": _("رقم الكراسة"), "value": "—", "sub": ""},
            {"label": _("موقف التسجيل"), "value": "—", "sub": ""},
            {"label": _("مسجل محلي"), "value": _("لا"), "sub": ""},
            {"label": _("مسجل خارجي"), "value": _("لا"), "sub": ""},
            {"label": _("موقوف"), "value": _("لا"), "sub": ""},
            {"label": _("مشطوب"), "value": _("لا"), "sub": ""},
            {"label": _("الوكيل"), "value": "—", "sub": ""},
            {"label": _("رقم اللجنة"), "value": "—", "sub": ""},
            {"label": _("موقف التسجيل (قديم)"), "value": "—", "sub": ""},
        ]
    return [
        {
            "label": _("كود المورد"),
            "value": vendor.supplier_id or "—",
            "sub": vendor.name_en or "",
        },
        {
            "label": _("أسم المورد / عربى"),
            "value": vendor.name_ar or "—",
            "sub": vendor.name_en or "",
        },
        {
            "label": _("نوع الكراسة"),
            "value": _display(vendor.vendor_type),
            "sub": _display(vendor.category),
        },
        {
            "label": _("رقم الكراسة"),
            "value": vendor.booklet_no or "—",
            "sub": _display(vendor.vendor_type),
        },
        {
            "label": _("موقف التسجيل"),
            "value": _display(vendor.registration_status),
            "sub": _display(vendor.country),
        },
        {
            "label": _("مسجل محلي"),
            "value": _yes_no(vendor.registered_local),
            "sub": "",
        },
        {
            "label": _("مسجل خارجي"),
            "value": _yes_no(vendor.registered_foreign),
            "sub": "",
        },
        {
            "label": _("موقوف"),
            "value": _yes_no(vendor.suspended),
            "sub": "",
        },
        {
            "label": _("مشطوب"),
            "value": _yes_no(vendor.struck_off),
            "sub": "",
        },
        {
            "label": _("الوكيل"),
            "value": vendor.agent_name or "—",
            "sub": vendor.agent_phone_1 or "",
        },
        {
            "label": _("رقم اللجنة"),
            "value": vendor.committee_no or "—",
            "sub": _fmt(vendor.committee_date),
        },
        {
            "label": _("موقف التسجيل (قديم)"),
            "value": _display(vendor.legacy_status),
            "sub": _("معتمد A") + ": " + (
                _yes_no(vendor.certified.is_yes) if vendor.certified else "—"
            ),
        },
    ]



def _vendor_sections(vendor):
    """Non-empty vendor fields grouped for the detail page."""
    def rows(*pairs):
        return [{"label": label, "value": _fmt(value)} for label, value in pairs if _fmt(value)]

    flags = []
    if vendor.registered_local:
        flags.append({"label": _("مسجل محليًا"), "value": _("نعم")})
    if vendor.registered_foreign:
        flags.append({"label": _("مسجل بالخارج"), "value": _("نعم")})
    if vendor.suspended:
        flags.append({"label": _("موقوف"), "value": _("نعم")})
    if vendor.struck_off:
        flags.append({"label": _("مشطوب"), "value": _("نعم")})

    sections = [
        {
            "title": _("بيانات التسجيل"),
            "rows": rows(
                (_("كود المورد"), vendor.supplier_id),
                (_("الاسم بالعربية"), vendor.name_ar),
                (_("الاسم بالإنجليزية"), vendor.name_en),
                (_("نوع الكراسة"), vendor.vendor_type),
                (_("موقف التسجيل"), vendor.registration_status),
                (_("موقف التسجيل (قديم)"), vendor.legacy_status),
                (_("التصنيف"), vendor.category),
                (_("معتمد A"), vendor.certified),
                (_("الدولة"), vendor.country),
                (_("رقم الكراسة"), vendor.booklet_no),
                (_("رقم اللجنة"), vendor.committee_no),
                (_("تاريخ اللجنة"), vendor.committee_date),
                (_("اللجنة"), vendor.committee),
                (_("رقم SAP"), vendor.sap_no),
                (_("مورد CD"), vendor.cd_vendor),
                (_("مسجل البيانات"), vendor.data_registrar),
                (_("المنطقة الحرة"), vendor.free_zone),
                (_("مستندات الوكالة"), vendor.agency_documents),
                (_("تاريخ الإنشاء"), vendor.created_at),
            ),
        },
        {
            "title": _("بيانات التواصل"),
            "rows": rows(
                (_("البريد الإلكتروني"), vendor.email),
                (_("بريد إلكتروني ٢"), vendor.email_2),
                (_("بريد إلكتروني ٣"), vendor.email_3),
                (_("هاتف ١"), vendor.phone),
                (_("هاتف ٢"), vendor.phone_2),
                (_("هاتف ٣"), vendor.phone_3),
                (_("محمول ١"), vendor.mobile),
                (_("محمول ٢"), vendor.mobile_2),
                (_("محمول ٣"), vendor.mobile_3),
                (_("فاكس ١"), vendor.fax_1),
                (_("فاكس ٢"), vendor.fax_2),
                (_("الموقع الإلكتروني"), vendor.website),
                (_("العنوان"), vendor.address),
                (_("مسؤول التواصل"), vendor.contact_person),
                (_("اسم المالك"), vendor.owner_name),
            ),
        },
        {
            "title": _("المستندات والتواريخ"),
            "rows": rows(
                (_("رقم السجل التجاري"), vendor.trade_register_no),
                (_("انتهاء السجل التجاري"), vendor.trade_register_expiry),
                (_("رقم البطاقة الضريبية"), vendor.tax_card_no),
                (_("انتهاء البطاقة الضريبية"), vendor.tax_card_expiry),
                (_("رقم ضريبة القيمة المضافة"), vendor.vat_no),
                (_("انتهاء ضريبة القيمة المضافة"), vendor.vat_expiry),
            ),
        },
        {
            "title": _("رأس المال"),
            "rows": rows(
                (_("رأس المال"), vendor.capital_amount),
                (_("العملة"), vendor.capital_currency),
            ),
        },
        {
            "title": _("الوكيل"),
            "rows": rows(
                (_("الوكيل"), vendor.agent_name),
                (_("هاتف ١"), vendor.agent_phone_1),
                (_("هاتف ٢"), vendor.agent_phone_2),
                (_("هاتف ٣"), vendor.agent_phone_3),
                (_("محمول ١"), vendor.agent_mobile_1),
                (_("محمول ٢"), vendor.agent_mobile_2),
                (_("محمول ٣"), vendor.agent_mobile_3),
                (_("فاكس ١"), vendor.agent_fax_1),
                (_("فاكس ٢"), vendor.agent_fax_2),
                (_("فاكس ٣"), vendor.agent_fax_3),
                (_("بريد إلكتروني ١"), vendor.agent_email_1),
                (_("بريد إلكتروني ٢"), vendor.agent_email_2),
                (_("بريد إلكتروني ٣"), vendor.agent_email_3),
                (_("العنوان"), vendor.agent_address),
            ),
        },
        {
            "title": _("ملاحظات"),
            "rows": rows(
                (_("ملاحظات"), vendor.notes),
                (_("ملاحظات خاصة"), vendor.notes_special),
                (_("ملاحظات ٢"), vendor.notes_2),
            ),
        },
    ]
    if flags:
        sections.insert(1, {"title": _("الحالة"), "rows": flags})
    return [section for section in sections if section["rows"]]


def _vendor_neighbours(request, vendor):
    """Vendor immediately before/after ``vendor`` in the active list order.

    Uses the same ordering and the same search/filter params as the list view, so
    stepping through records matches what the user was looking at.
    """
    ordered = _apply_vendor_filters(
        Vendor.objects.annotate(sort_name=_vendor_sort_key()), request.GET
    )
    previous = (
        ordered.filter(Q(sort_name__lt=vendor.sort_name) | Q(sort_name=vendor.sort_name, pk__lt=vendor.pk))
        .order_by("-sort_name", "-pk")
        .first()
    )
    following = (
        ordered.filter(Q(sort_name__gt=vendor.sort_name) | Q(sort_name=vendor.sort_name, pk__gt=vendor.pk))
        .order_by("sort_name", "pk")
        .first()
    )
    return previous, following


@login_required
def vendor_detail(request, pk):
    vendor = get_object_or_404(
        Vendor.objects.select_related(
            "vendor_type",
            "registration_status",
            "legacy_status",
            "category",
            "certified",
            "country",
            "free_zone",
            "data_registrar",
            "capital_currency",
        ).annotate(sort_name=_vendor_sort_key()),
        pk=pk,
    )
    previous_vendor, next_vendor = _vendor_neighbours(request, vendor)
    orders = vendor.orders.select_related("task_request", "currency").all()
    operations = (
        vendor.operation_links.select_related("task_request", "vendor_class")
        .order_by("-task_request__received_date", "-id")
    )
    return render(
        request,
        "purchasing/vendor_detail.html",
        {
            "vendor": vendor,
            "sections": _vendor_sections(vendor),
            "header_cards": _supplier_header_cards(vendor),
            "agents": vendor.agents.all(),
            "contacts": vendor.contacts.all(),
            "activities": vendor.activities.select_related(
                "activity__category",
                "registration_type",
                "capacity",
                "origin_country",
                "origin",
            ).order_by("activity__code"),
            "operations": operations,
            "orders": orders,
            "order_total": orders.aggregate(total=Sum("amount"))["total"] or 0,
            "previous_vendor": previous_vendor,
            "next_vendor": next_vendor,
            "nav_query": _filter_query(request.GET),
        },
    )


# ---------------------------------------------------------------------------
# المشتريات — شاشة تسجيل قائمة الموردين للعملية (نموذج Access رقم 3)
# ---------------------------------------------------------------------------


def _operation_queryset():
    return TaskRequest.objects.select_related(
        "currency",
        "project",
        "requesting_entity",
        "region",
        "file_administration",
        "execution_method",
        "receiver",
        "executor",
        "follower",
    ).order_by("-received_date", "-id")


@login_required
def vendor_search_api(request):
    """Lightweight vendor search JSON endpoint for operation vendor picker."""
    q = (request.GET.get("q") or "").strip()
    exclude_op = (request.GET.get("exclude_op") or "").strip()
    vendors = Vendor.objects.select_related("registration_status")
    if exclude_op.isdigit():
        linked_ids = OperationVendor.objects.filter(
            task_request_id=int(exclude_op)
        ).values_list("vendor_id", flat=True)
        vendors = vendors.exclude(pk__in=linked_ids)
    if q:
        vendors = vendors.filter(
            Q(supplier_id__icontains=q)
            | Q(name_ar__icontains=q)
            | Q(name_en__icontains=q)
            | Q(activities__activity__name_ar__icontains=q)
            | Q(activities__activity__name_en__icontains=q)
        ).distinct()
    items = [
        {
            "id": v.pk,
            "supplier_id": v.supplier_id,
            "name": v.name,
            "status": v.registration_status.name if v.registration_status else "",
        }
        for v in vendors.order_by("supplier_id")[:25]
    ]
    return JsonResponse({"results": items})


@login_required
def operation_screen(request, pk=None):
    """قائمة موردي العملية: كل بيانات العملية وسجل الموردين المسجلين عليها."""
    if pk is None and (request.GET.get("op") or "").strip():
        op_lookup = request.GET.get("op", "").strip()
        matched = (
            _operation_queryset()
            .filter(Q(number__iexact=op_lookup) | Q(operation_no__iexact=op_lookup))
            .first()
        )
        if matched is not None:
            return redirect("purchasing:operation_detail", pk=matched.pk)
        messages.error(request, _("لم يتم العثور على عملية برقم «{}».").format(op_lookup))

    if pk is None:
        return rfq(request)

    operation = get_object_or_404(_operation_queryset(), pk=pk)

    if request.method == "POST":
        if operation is None:
            raise Http404(_("لا توجد عملية شراء"))
        action = request.POST.get("action", "")
        if action == "add_vendor":
            raw_vendor = (request.POST.get("vendor") or "").strip()
            raw_supplier = (request.POST.get("supplier_id") or "").strip()
            vendor = None
            if raw_vendor.isdigit():
                vendor = Vendor.objects.filter(pk=int(raw_vendor)).first()
            elif raw_supplier:
                vendor = Vendor.objects.filter(supplier_id__iexact=raw_supplier).first()
            elif raw_vendor:
                vendor = Vendor.objects.filter(supplier_id__iexact=raw_vendor).first()
            vendor_class = VendorClass.objects.filter(
                pk=request.POST.get("vendor_class") or 0
            ).first()
            if vendor is None:
                messages.error(request, _("اختر موردًا صحيحًا لإضافته إلى القائمة."))
            elif OperationVendor.objects.filter(
                task_request=operation, vendor=vendor
            ).exists():
                messages.info(
                    request, _("المورد {} مسجل بالفعل على هذه العملية.").format(vendor)
                )
            else:
                OperationVendor.objects.create(
                    task_request=operation, vendor=vendor, vendor_class=vendor_class
                )
                messages.success(
                    request, _("تمت إضافة المورد {} إلى قائمة العملية.").format(vendor)
                )
        elif action == "remove_vendor":
            link = OperationVendor.objects.filter(
                pk=request.POST.get("link") or 0, task_request=operation
            ).first()
            if link is not None:
                vendor = link.vendor
                link.delete()
                messages.success(request, _("تم حذف المورد {} من القائمة.").format(vendor))
        elif action == "stage":
            stage = request.POST.get("stage", "")
            if stage in TaskRequest.Stage.values:
                operation.stage = stage
                operation.save(update_fields=["stage", "updated_at"])
                messages.success(
                    request, _("تم تحديث القائمة إلى: {}.").format(operation.get_stage_display())
                )
        return redirect("purchasing:operation_detail", pk=operation.pk)

    links = (
        OperationVendor.objects.filter(task_request=operation)
        .select_related("vendor", "vendor__registration_status", "vendor_class")
        if operation
        else OperationVendor.objects.none()
    )
    class_a = links.filter(vendor_class__name__iexact="A").count()
    op_orders = (
        operation.purchase_orders.select_related("vendor", "currency").all()
        if operation
        else PurchaseOrder.objects.none()
    )
    total_operations = _operation_queryset().count()
    current_year = (
        operation.received_date.year
        if operation and operation.received_date
        else date.today().year
    )
    year_operations = _operation_queryset().filter(received_date__year=current_year).count()

    return render(
        request,
        "purchasing/operation_vendors.html",
        {
            "operation": operation,
            "operations": _operation_queryset()[:100],
            "links": links,
            "vendors_count": links.count(),
            "vendor_classes": VendorClass.objects.all(),
            "class_a": class_a,
            "stages": TaskRequest.Stage.choices,
            "purchase_orders": op_orders,
            "total_operations": total_operations,
            "year_operations": year_operations,
            "year": operation.received_date.year if operation else date.today().year,
        },
    )


@login_required
def operation_edit(request, pk):
    """تعديل بيانات دورة المناقصة والتنفيذ والمتابعة للعملية."""
    operation = get_object_or_404(_operation_queryset(), pk=pk)
    if request.method == "POST":
        form = TaskRequestCycleForm(request.POST, instance=operation)
        if form.is_valid():
            form.save()
            messages.success(
                request, _("تم تحديث بيانات العملية {}.").format(operation.number)
            )
            return redirect("purchasing:operation_detail", pk=operation.pk)
    else:
        form = TaskRequestCycleForm(instance=operation)
    return render(
        request,
        "purchasing/operation_form.html",
        {"operation": operation, "form": form},
    )


@login_required
def operation_evaluation(request, pk):
    """شاشة تقييم موردي العملية (Evaluation — 4.png)."""
    operation = get_object_or_404(_operation_queryset(), pk=pk)
    qs = OperationVendor.objects.filter(task_request=operation).select_related(
        "vendor", "vendor_class"
    )
    EvalFormSet = modelformset_factory(
        OperationVendor, form=OperationVendorEvaluationForm, extra=0
    )
    if request.method == "POST":
        formset = EvalFormSet(request.POST, queryset=qs)
        if formset.is_valid():
            formset.save()
            messages.success(
                request, _("تم حفظ تقييم الموردين للعملية {}.").format(operation.number)
            )
            return redirect("purchasing:operation_evaluation", pk=operation.pk)
    else:
        formset = EvalFormSet(queryset=qs)

    return render(
        request,
        "purchasing/operation_evaluation.html",
        {"operation": operation, "formset": formset},
    )


@login_required
def operation_print(request, pk):
    """نسخة للطباعة من قائمة موردي العملية."""
    operation = get_object_or_404(
        TaskRequest.objects.select_related(
            "currency",
            "project",
            "requesting_entity",
            "region",
            "file_administration",
            "execution_method",
            "receiver",
        ),
        pk=pk,
    )
    # The Access buttons «طباعة القائمة A» / «E» print the same vendor list in
    # Arabic or English; A/E is not a vendor class.  Keep accepting the old
    # ``class`` query parameter so existing bookmarks still work.
    wanted = request.GET.get("lang", request.GET.get("class", "")).strip().lower()
    list_lang = "en" if wanted in {"e", "en", "english"} else "ar"
    links = OperationVendor.objects.filter(task_request=operation).select_related(
        "vendor", "vendor__registration_status", "vendor_class"
    )
    with translation.override(list_lang):
        return render(
            request,
            "purchasing/operation_print.html",
            {"operation": operation, "links": links, "list_lang": list_lang},
        )


@login_required
def _vendor_form_screen(request, vendor):
    """شاشة إدخال/تعديل بيانات المورد مع أنشطته (نموذج Access «New Vendor Enter»)."""
    if request.method == "POST":
        form = VendorForm(request.POST, instance=vendor)
        if form.is_valid():
            saved = form.save()
            messages.success(request, _("تم حفظ بيانات المورد {}.").format(saved.name))
            return redirect("purchasing:vendor_edit", pk=saved.pk)
    else:
        form = VendorForm(instance=vendor)

    previous_vendor = None
    next_vendor = None
    if vendor is not None:
        previous_vendor, next_vendor = _vendor_neighbours(request, vendor)

    return render(
        request,
        "purchasing/vendor_form.html",
        {
            "form": form,
            "vendor": vendor,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("تعديل بيانات المورد") if vendor else _("مورد جديد"),
            "cancel_url": (
                reverse("purchasing:vendor_detail", args=[vendor.pk])
                if vendor
                else reverse("purchasing:vendor_list")
            ),
            "cancel_label": _("بيانات المورد") if vendor else _("الموردون"),
            "activity_form": VendorActivityForm() if vendor else None,
            "activities": (
                vendor.activities.select_related(
                    "activity__category",
                    "registration_type",
                    "capacity",
                    "origin_country",
                    "origin",
                ).order_by("activity__code")
                if vendor
                else []
            ),
            "previous_vendor": previous_vendor,
            "next_vendor": next_vendor,
            "total_vendors": Vendor.objects.count(),
        },
    )


@login_required
def vendor_create(request):
    return _vendor_form_screen(request, None)


@login_required
def vendor_edit(request, pk):
    vendor = get_object_or_404(
        Vendor.objects.select_related(
            "vendor_type",
            "registration_status",
            "legacy_status",
            "category",
            "certified",
            "country",
            "free_zone",
            "data_registrar",
            "capital_currency",
        ).annotate(sort_name=_vendor_sort_key()),
        pk=pk,
    )
    return _vendor_form_screen(request, vendor)




@login_required
@require_POST
def vendor_activity_add(request, pk):
    vendor = get_object_or_404(Vendor, pk=pk)
    form = VendorActivityForm(request.POST)
    if form.is_valid():
        values = form.cleaned_data
        VendorActivity.objects.update_or_create(
            vendor=vendor,
            activity=values["activity"],
            defaults={
                "registration_type": values["registration_type"],
                "capacity": values["capacity"],
                "brand": values["brand"],
                "origin_country": values["origin_country"],
                "origin": values["origin"],
                "original_factory": values["original_factory"],
                "notes": values["notes"],
            },
        )
        messages.success(request, _("تمت إضافة النشاط للمورد {}.").format(vendor.name))
    else:
        messages.error(request, _("تعذر إضافة النشاط، راجع البيانات المدخلة."))
    return redirect("purchasing:vendor_edit", pk=vendor.pk)


@login_required
@require_POST
def vendor_activity_remove(request, pk, link_pk):
    vendor = get_object_or_404(Vendor, pk=pk)
    VendorActivity.objects.filter(vendor=vendor, pk=link_pk).delete()
    messages.success(request, _("تم حذف النشاط من المورد {}.").format(vendor.name))
    return redirect("purchasing:vendor_edit", pk=vendor.pk)


@login_required
def vendor_activity_edit(request, pk, link_pk):
    """Edit one registered activity of a vendor (row action in ActivitiesTable)."""
    vendor = get_object_or_404(Vendor, pk=pk)
    activity = get_object_or_404(
        VendorActivity.objects.select_related("activity"),
        vendor=vendor,
        pk=link_pk,
    )
    if request.method == "POST":
        form = VendorActivityForm(request.POST, instance=activity)
        if form.is_valid():
            duplicate = (
                VendorActivity.objects.filter(
                    vendor=vendor, activity=form.cleaned_data["activity"]
                )
                .exclude(pk=activity.pk)
                .exists()
            )
            if duplicate:
                form.add_error("activity", _("هذا النشاط مسجل بالفعل لهذا المورد."))
            else:
                form.save()
                messages.success(
                    request, _("تم تحديث نشاط المورد {}.").format(vendor.name)
                )
                return redirect("purchasing:vendor_edit", pk=vendor.pk)
    else:
        form = VendorActivityForm(instance=activity)
    return render(
        request,
        "purchasing/vendor_activity_edit.html",
        {
            "vendor": vendor,
            "activity": activity,
            "form": form,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("تعديل نشاط المورد"),
        },
    )


@login_required
def vendor_activities(request):
    """Cross-vendor activity catalogue (sidebar «الأنشطة»)."""
    query = (request.GET.get("q") or "").strip()
    activities = (
        Activity.objects.select_related("category")
        .annotate(vendor_count=Count("vendors", distinct=True))
        .order_by("code")
    )
    if query:
        activities = activities.filter(
            Q(code__icontains=query)
            | Q(name_ar__icontains=query)
            | Q(name_en__icontains=query)
            | Q(category__name_ar__icontains=query)
            | Q(category__name_en__icontains=query)
        )
    paginator = Paginator(activities, 50)
    page = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "purchasing/vendor_activities.html",
        {"page_obj": page, "query": query, "total": paginator.count},
    )


@login_required
def vendor_contacts(request, pk):
    """List and manage contacts for a vendor."""
    vendor = get_object_or_404(Vendor, pk=pk)
    contacts = vendor.contacts.all()
    if request.method == "POST":
        form = VendorContactForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.vendor = vendor
            contact.save()
            messages.success(request, _("تمت إضافة جهة الاتصال."))
            return redirect("purchasing:vendor_contacts", pk=vendor.pk)
    else:
        form = VendorContactForm()
    return render(
        request,
        "purchasing/vendor_contacts.html",
        {
            "vendor": vendor,
            "contacts": contacts,
            "form": form,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("جهات اتصال المورد"),
        },
    )


@login_required
def vendor_contact_edit(request, pk, contact_pk):
    """Edit a vendor contact."""
    vendor = get_object_or_404(Vendor, pk=pk)
    contact = get_object_or_404(VendorContact, pk=contact_pk, vendor=vendor)
    if request.method == "POST":
        form = VendorContactForm(request.POST, instance=contact)
        if form.is_valid():
            form.save()
            messages.success(request, _("تم تحديث جهة الاتصال."))
            return redirect("purchasing:vendor_contacts", pk=vendor.pk)
    else:
        form = VendorContactForm(instance=contact)
    return render(
        request,
        "purchasing/vendor_contact_form.html",
        {
            "vendor": vendor,
            "contact": contact,
            "form": form,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("تعديل جهة الاتصال"),
        },
    )


@login_required
@require_POST
def vendor_contact_delete(request, pk, contact_pk):
    """Delete a vendor contact."""
    vendor = get_object_or_404(Vendor, pk=pk)
    contact = get_object_or_404(VendorContact, pk=contact_pk, vendor=vendor)
    contact.delete()
    messages.success(request, _("تم حذف جهة الاتصال."))
    return redirect("purchasing:vendor_contacts", pk=vendor.pk)


@login_required
def vendor_agents(request, pk):
    """List and manage agents (وكلاء) for a vendor."""
    vendor = get_object_or_404(Vendor, pk=pk)
    agents = vendor.agents.all()
    if request.method == "POST":
        form = VendorAgentForm(request.POST)
        if form.is_valid():
            agent = form.save(commit=False)
            agent.vendor = vendor
            agent.save()
            messages.success(request, _("تمت إضافة الوكيل."))
            return redirect("purchasing:vendor_agents", pk=vendor.pk)
    else:
        form = VendorAgentForm()
    return render(
        request,
        "purchasing/vendor_agents.html",
        {
            "vendor": vendor,
            "agents": agents,
            "form": form,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("وكلاء المورد"),
        },
    )


@login_required
def vendor_agent_edit(request, pk, agent_pk):
    """Edit a vendor agent."""
    vendor = get_object_or_404(Vendor, pk=pk)
    agent = get_object_or_404(VendorAgent, pk=agent_pk, vendor=vendor)
    if request.method == "POST":
        form = VendorAgentForm(request.POST, instance=agent)
        if form.is_valid():
            form.save()
            messages.success(request, _("تم تحديث الوكيل."))
            return redirect("purchasing:vendor_agents", pk=vendor.pk)
    else:
        form = VendorAgentForm(instance=agent)
    return render(
        request,
        "purchasing/vendor_agent_form.html",
        {
            "vendor": vendor,
            "agent": agent,
            "form": form,
            "header_cards": _supplier_header_cards(vendor),
            "title": _("تعديل الوكيل"),
        },
    )


@login_required
@require_POST
def vendor_agent_delete(request, pk, agent_pk):
    """Delete a vendor agent."""
    vendor = get_object_or_404(Vendor, pk=pk)
    agent = get_object_or_404(VendorAgent, pk=agent_pk, vendor=vendor)
    agent.delete()
    messages.success(request, _("تم حذف الوكيل."))
    return redirect("purchasing:vendor_agents", pk=vendor.pk)


def _bar_rows(queryset, field, fallback_label=None, limit=10):
    """Aggregate counts by ``field`` into percentage bars."""
    raw = (
        queryset.values(field)
        .annotate(count=Count("id"))
        .order_by("-count")[:limit]
    )
    rows = [
        {"label": row[field] or fallback_label or _("غير محدد"), "count": row["count"]}
        for row in raw
    ]
    top = max((r["count"] for r in rows), default=0)
    for row in rows:
        row["pct"] = round(row["count"] / top * 100) if top else 0
    return rows


def _csv_response(filename, header, rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    return response


@login_required
def reports(request):
    """التقارير التشغيلية وتقارير انتهاء مستندات الموردين مع التصدير إلى CSV."""
    ops = TaskRequest.objects.select_related(
        "file_administration", "region", "execution_method", "requesting_entity", "currency"
    ).order_by("-received_date", "-id")

    file_admin_id = (request.GET.get("file_admin") or "").strip()
    region_id = (request.GET.get("region") or "").strip()
    method_id = (request.GET.get("method") or "").strip()
    state = (request.GET.get("state") or "").strip()

    if file_admin_id.isdigit():
        ops = ops.filter(file_administration_id=int(file_admin_id))
    if region_id.isdigit():
        ops = ops.filter(region_id=int(region_id))
    if method_id.isdigit():
        ops = ops.filter(execution_method_id=int(method_id))
    if state in TaskRequest.State.values:
        ops = ops.filter(state=state)

    soon = date.today() + timedelta(days=30)
    expiring_vendors = Vendor.objects.filter(
        Q(trade_register_expiry__lte=soon)
        | Q(tax_card_expiry__lte=soon)
        | Q(vat_expiry__lte=soon)
    ).select_related("registration_status", "country").order_by("supplier_id")

    export = (request.GET.get("export") or "").strip()
    if export == "operations":
        return _csv_response(
            "operations_report.csv",
            [
                "رقم العملية",
                "تاريخ الاستلام",
                "الموقف العام",
                "إدارة الملف",
                "طريقة التنفيذ",
                "المنطقة",
                "الجهة الطالبة",
                "القيمة التقديرية",
                "العملة",
                "بيان المهمات",
            ],
            [
                [
                    op.number,
                    op.received_date.strftime("%Y-%m-%d"),
                    op.get_state_display(),
                    str(op.file_administration or ""),
                    str(op.execution_method or ""),
                    str(op.region or ""),
                    str(op.requesting_entity or ""),
                    str(op.estimated_value),
                    str(op.currency or ""),
                    op.statement,
                ]
                for op in ops[:5000]
            ],
        )
    if export == "expiring_vendors":
        return _csv_response(
            "expiring_vendor_docs.csv",
            [
                "كود المورد",
                "اسم المورد",
                "موقف التسجيل",
                "انتهاء السجل التجاري",
                "انتهاء البطاقة الضريبية",
                "انتهاء ضريبة القيمة المضافة",
            ],
            [
                [
                    v.supplier_id,
                    v.name,
                    str(v.registration_status or ""),
                    v.trade_register_expiry.strftime("%Y-%m-%d") if v.trade_register_expiry else "",
                    v.tax_card_expiry.strftime("%Y-%m-%d") if v.tax_card_expiry else "",
                    v.vat_expiry.strftime("%Y-%m-%d") if v.vat_expiry else "",
                ]
                for v in expiring_vendors
            ],
        )
    if export == "orders":
        orders_qs = PurchaseOrder.objects.select_related(
            "task_request", "vendor", "currency", "follower"
        ).order_by("-po_date", "-created_at")
        return _csv_response(
            "purchase_orders_report.csv",
            [
                "الرقم",
                "رقم أمر التوريد",
                "تاريخ الأمر",
                "العملية",
                "المورد",
                "المبلغ",
                "العملة",
                "الحالة",
                "إذن الإضافة",
                "Perfect Order %",
            ],
            [
                [
                    po.number,
                    po.po_number,
                    po.po_date.strftime("%Y-%m-%d") if po.po_date else "",
                    po.task_request.number if po.task_request else "",
                    po.vendor_display,
                    str(po.amount),
                    str(po.currency or ""),
                    po.get_status_display(),
                    po.addition_permit_no,
                    f"{po.perfect_order_pct}%",
                ]
                for po in orders_qs
            ],
        )

    currency_totals = (
        ops.values("currency__name")
        .annotate(count=Count("id"), total=Sum("estimated_value"))
        .order_by("-count")
    )
    po_currency_totals = (
        PurchaseOrder.objects.values("currency__name")
        .annotate(count=Count("id"), total=Sum("amount"))
        .order_by("-count")
    )

    return render(
        request,
        "purchasing/reports.html",
        {
            "operations": ops[:50],
            "ops_count": ops.count(),
            "expiring_vendors": expiring_vendors[:50],
            "expiring_count": expiring_vendors.count(),
            "currency_totals": currency_totals,
            "po_currency_totals": po_currency_totals,
            "file_admins": FileAdministration.objects.all(),
            "regions": Region.objects.all(),
            "methods": ExecutionMethod.objects.all(),
            "states": TaskRequest.State.choices,
            "file_admin_id": file_admin_id,
            "region_id": region_id,
            "method_id": method_id,
            "state": state,
        },
    )


@login_required
def statistics(request):
    """لوحة الإحصائيات الشاملة للعمليات وأوامر التوريد وسجل الموردين."""
    ops = TaskRequest.objects.all()
    vendors = Vendor.objects.all()
    orders = PurchaseOrder.objects.all()

    total_orders = orders.count()
    perfect_filter = {f: True for f in PurchaseOrder.PERFECT_ORDER_FIELDS}
    perfect_orders = orders.filter(**perfect_filter).count()

    stage_counts = {
        row["stage"]: row["count"]
        for row in ops.values("stage").annotate(count=Count("id"))
    }
    stage_max = max(stage_counts.values(), default=0)
    stage_rows = [
        {
            "label": label,
            "count": stage_counts.get(val, 0),
            "pct": round(stage_counts.get(val, 0) / stage_max * 100) if stage_max else 0,
        }
        for val, label in TaskRequest.Stage.choices
    ]

    return render(
        request,
        "purchasing/statistics.html",
        {
            "total_ops": ops.count(),
            "open_ops": ops.filter(state=TaskRequest.State.OPEN).count(),
            "total_vendors": vendors.count(),
            "total_activities": VendorActivity.objects.count(),
            "total_orders": total_orders,
            "perfect_orders": perfect_orders,
            "perfect_pct": round(perfect_orders / total_orders * 100) if total_orders else 0,
            "ops_by_admin": _bar_rows(ops, "file_administration__name"),
            "ops_by_method": _bar_rows(ops, "execution_method__name"),
            "ops_by_region": _bar_rows(ops, "region__name"),
            "ops_by_stage": stage_rows,
            "vendors_by_status": _bar_rows(vendors, "registration_status__name"),
            "vendors_by_type": _bar_rows(vendors, "vendor_type__name"),
            "vendors_by_country": _bar_rows(vendors, "country__name", limit=8),
            "top_categories": _bar_rows(
                VendorActivity.objects.all(), "activity__category__name_ar", limit=8
            ),
            "orders_by_currency": _bar_rows(orders, "currency__name"),
        },
    )


# ---------------------------------------------------------------------------
# طلبات المهمات (RFQ)
# ---------------------------------------------------------------------------


@login_required
def rfq(request):
    qs = TaskRequest.objects.select_related(
        "requesting_entity",
        "currency",
        "region",
        "file_administration",
        "execution_method",
        "receiver",
    ).order_by("-received_date", "-id")

    query = (request.GET.get("q") or "").strip()
    state = (request.GET.get("state") or "").strip()
    file_admin_id = (request.GET.get("file_admin") or "").strip()
    region_id = (request.GET.get("region") or "").strip()
    method_id = (request.GET.get("method") or "").strip()

    if query:
        qs = qs.filter(
            Q(number__icontains=query)
            | Q(statement__icontains=query)
            | Q(sap_no__icontains=query)
            | Q(customer_code__icontains=query)
            | Q(requesting_entity__name__icontains=query)
        )
    if state in TaskRequest.State.values:
        qs = qs.filter(state=state)
    if file_admin_id.isdigit():
        qs = qs.filter(file_administration_id=int(file_admin_id))
    if region_id.isdigit():
        qs = qs.filter(region_id=int(region_id))
    if method_id.isdigit():
        qs = qs.filter(execution_method_id=int(method_id))

    paginator = Paginator(qs, 50)
    page = paginator.get_page(request.GET.get("page"))

    rfq_params = {
        k: v
        for k, v in (
            ("q", query),
            ("state", state),
            ("file_admin", file_admin_id),
            ("region", region_id),
            ("method", method_id),
        )
        if v
    }
    filter_query = f"{urlencode(rfq_params)}&" if rfq_params else ""

    return render(
        request,
        "purchasing/task_request_list.html",
        {
            "task_requests": page,
            "page_obj": page,
            "paginator": paginator,
            "received_count": paginator.count,
            "total_count": TaskRequest.objects.count(),
            "open_count": TaskRequest.objects.filter(state=TaskRequest.State.OPEN).count(),
            "query": query,
            "state": state,
            "file_admin_id": file_admin_id,
            "region_id": region_id,
            "method_id": method_id,
            "filter_query": filter_query,
            "states": TaskRequest.State.choices,
            "file_admins": FileAdministration.objects.all(),
            "regions": Region.objects.all(),
            "methods": ExecutionMethod.objects.all(),
            "year": date.today().year,
        },
    )


@login_required
def rfq_create(request, pk=None):
    """Create a task request, or edit one when a pk is supplied."""
    instance = get_object_or_404(TaskRequest, pk=pk) if pk else None
    if request.method == "POST":
        form = TaskRequestForm(request.POST, instance=instance)
        if form.is_valid():
            task_request = form.save()
            messages.success(
                request, _("تم حفظ طلب المهمات {}.").format(task_request.number)
            )
            return redirect(task_request)
    else:
        form = TaskRequestForm(instance=instance)
    return render(
        request,
        "purchasing/task_request_form.html",
        {
            "form": form,
            "instance": instance,
            "year": date.today().year,
            "title": _("تعديل طلب المهمات") if instance else _("طلب مهمات جديد"),
        },
    )


TASK_REQUEST_DETAIL_GROUPS = (
    (
        _lazy("بيانات العملية والطلب"),
        (
            "number",
            "operation_no",
            "year",
            "previous",
            "received_date",
            "state",
            "estimated_value",
            "currency",
            "execution_method",
            "statement",
        ),
    ),
    (
        _lazy("الجهة والموقع التنظيمي"),
        (
            "customer_code",
            "client",
            "cost_center",
            "project",
            "requesting_entity",
            "region_code",
            "location",
            "region",
            "file_administration",
            "main_sector",
            "general_administration",
            "administration",
            "section",
        ),
    ),
    (
        _lazy("إعداد قائمة الموردين"),
        (
            "receiver",
            "list_executor",
            "purchasing_department",
            "vendor_documents",
            "vendors_list_due",
            "vendors_list_approval_date",
            "items_due",
            "representative",
            "delegate",
            "stage",
        ),
    ),
    (
        _lazy("التنفيذ والموازنة"),
        (
            "executor",
            "follower",
            "committee_type",
            "tender_days",
            "budget",
            "purchase_order_status",
            "sap_no",
            "maker_name",
            "general_supplies",
        ),
    ),
    (
        _lazy("مواعيد المناقصة والمتابعة"),
        (
            "tender_issue_date",
            "technical_opening_date",
            "offers_sent_date",
            "technical_report_date",
            "financial_opening_date",
            "committee_review_date",
            "committee_approval_date",
            "execution_due",
            "list_prepared_date",
            "list_sent_requester_date",
            "list_sent_bd_date",
            "list_approved_requester_date",
            "list_approved_bd_date",
            "followup_due",
        ),
    ),
    (
        _lazy("المواصفات والملاحظات"),
        (
            "technical_specs",
            "request_image",
            "notes",
            "execution_notes",
            "followup_notes",
            "request_notes",
        ),
    ),
    (
        _lazy("بيانات السجل"),
        ("source_all_id", "created_at", "updated_at"),
    ),
)

TASK_REQUEST_DETAIL_WIDE_FIELDS = {
    "statement",
    "vendor_documents",
    "technical_specs",
    "request_image",
    "notes",
    "execution_notes",
    "followup_notes",
    "request_notes",
}


def _task_request_rows(task_request):
    """Return all request fields as display-ready label/value pairs."""
    def cell(field):
        value = getattr(task_request, field.name)
        if value in (None, ""):
            return "—"
        if isinstance(value, datetime):
            return value.strftime("%d/%m/%Y %H:%M")
        if isinstance(value, date):
            return value.strftime("%d/%m/%Y")
        if isinstance(value, bool):
            return _("نعم") if value else _("لا")
        if isinstance(value, Decimal):
            return f"{value:,.2f}"
        if field.choices:
            return getattr(task_request, f"get_{field.name}_display")()
        return str(value)

    return [
        {
            "name": field.name,
            "label": field.verbose_name,
            "value": cell(field),
            "wide": field.name in TASK_REQUEST_DETAIL_WIDE_FIELDS,
        }
        for field in task_request._meta.fields
        if field.name != "id"
    ]


def _task_request_detail_sections(task_request):
    rows = {row["name"]: row for row in _task_request_rows(task_request)}
    sections = []
    for title, field_names in TASK_REQUEST_DETAIL_GROUPS:
        section_rows = [rows.pop(name) for name in field_names if name in rows]
        if section_rows:
            sections.append({"title": title, "rows": section_rows})
    if rows:
        sections.append(
            {"title": _("بيانات إضافية"), "rows": list(rows.values())}
        )
    return sections


@login_required
def rfq_detail(request, pk):
    task_request = get_object_or_404(
        TaskRequest.objects.select_related(
            "previous",
            "currency",
            "client",
            "cost_center",
            "project",
            "requesting_entity",
            "location",
            "region",
            "file_administration",
            "execution_method",
            "receiver",
            "executor",
            "follower",
            "main_sector",
            "general_administration",
            "administration",
            "section",
        ),
        pk=pk,
    )
    return render(
        request,
        "purchasing/task_request_detail.html",
        {
            "task_request": task_request,
            "sections": _task_request_detail_sections(task_request),
            "vendor_count": task_request.vendor_links.count(),
            "purchase_orders": task_request.purchase_orders.select_related("vendor", "currency").all(),
        },
    )


# ---------------------------------------------------------------------------
# أوامر التوريد والشراء والمتابعة (Perchase Orders)
# ---------------------------------------------------------------------------


@login_required
def order_list(request):
    qs = PurchaseOrder.objects.select_related(
        "task_request", "vendor", "currency", "follower"
    ).order_by("-po_date", "-created_at")

    query = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    currency_id = (request.GET.get("currency") or "").strip()
    follower_id = (request.GET.get("follower") or "").strip()

    if query:
        qs = qs.filter(
            Q(number__icontains=query)
            | Q(po_number__icontains=query)
            | Q(sap_no__icontains=query)
            | Q(supplier_name__icontains=query)
            | Q(description__icontains=query)
            | Q(addition_permit_no__icontains=query)
            | Q(vendor__name_ar__icontains=query)
            | Q(vendor__name_en__icontains=query)
            | Q(vendor__supplier_id__icontains=query)
            | Q(task_request__number__icontains=query)
        )
    if status in PurchaseOrder.Status.values:
        qs = qs.filter(status=status)
    if currency_id.isdigit():
        qs = qs.filter(currency_id=int(currency_id))
    if follower_id.isdigit():
        qs = qs.filter(follower_id=int(follower_id))

    paginator = Paginator(qs, 50)
    page = paginator.get_page(request.GET.get("page"))

    params = {
        k: v
        for k, v in (
            ("q", query),
            ("status", status),
            ("currency", currency_id),
            ("follower", follower_id),
        )
        if v
    }
    filter_query = f"{urlencode(params)}&" if params else ""

    all_orders = PurchaseOrder.objects.all()
    perfect_filter = {f: True for f in PurchaseOrder.PERFECT_ORDER_FIELDS}
    return render(
        request,
        "purchasing/order_list.html",
        {
            "orders": page,
            "page_obj": page,
            "paginator": paginator,
            "query": query,
            "status": status,
            "currency_id": currency_id,
            "follower_id": follower_id,
            "filter_query": filter_query,
            "statuses": PurchaseOrder.Status.choices,
            "currencies": Currency.objects.all(),
            "followers": StaffMember.objects.all(),
            "total_orders": all_orders.count(),
            "open_orders_count": all_orders.filter(status__in=OPEN_STATUSES).count(),
            "received_count": all_orders.filter(
                status=PurchaseOrder.Status.RECEIVED
            ).count(),
            "perfect_count": all_orders.filter(**perfect_filter).count(),
        },
    )


def _order_form_screen(request, order):
    initial = {}
    if order is None:
        op_id = (request.GET.get("operation") or "").strip()
        if op_id.isdigit():
            op = TaskRequest.objects.filter(pk=int(op_id)).first()
            if op is not None:
                initial["task_request"] = op
                initial["currency"] = op.currency
                initial["follower"] = op.follower
                initial["sap_no"] = op.sap_no
        vendor_id = (request.GET.get("vendor") or "").strip()
        if vendor_id.isdigit():
            v = Vendor.objects.filter(pk=int(vendor_id)).first()
            if v is not None:
                initial["vendor"] = v

    if request.method == "POST":
        form = PurchaseOrderForm(request.POST, instance=order)
        if form.is_valid():
            saved = form.save()
            messages.success(
                request, _("تم حفظ أمر التوريد {}.").format(saved.po_number or saved.number)
            )
            return redirect("purchasing:order_detail", pk=saved.pk)
    else:
        form = PurchaseOrderForm(instance=order, initial=initial)

    return render(
        request,
        "purchasing/order_form.html",
        {
            "form": form,
            "order": order,
            "title": _("تعديل أمر التوريد") if order else _("أمر توريد جديد"),
        },
    )


@login_required
def order_create(request):
    return _order_form_screen(request, None)


@login_required
def order_edit(request, pk):
    return _order_form_screen(request, get_object_or_404(PurchaseOrder, pk=pk))


def _po_sections(order):
    def rows(*pairs):
        return [{"label": label, "value": _fmt(value)} for label, value in pairs if _fmt(value)]

    sections = [
        {
            "title": _("بيانات أمر التوريد"),
            "rows": rows(
                (_("الرقم المرجعي"), order.number),
                (_("رقم أمر التوريد"), order.po_number),
                (_("تاريخ أمر التوريد"), order.po_date),
                (_("العملية"), order.task_request.number if order.task_request else ""),
                (_("المورد"), order.vendor_display),
                (_("المبلغ"), order.amount),
                (_("العملة"), order.currency),
                (_("المبلغ بالجنيه"), order.amount_egp),
                (_("المبلغ بالدولار"), order.amount_usd),
                (_("طريقة الدفع"), order.payment_method),
                (_("إسم المتابع"), order.follower),
                (_("رقم SAP"), order.sap_no),
                (_("السنة"), order.year),
                (_("الوصف"), order.description),
            ),
        },
        {
            "title": _("الشحن والتوريد والإفراج الجمركي"),
            "rows": rows(
                (_("تاريخ فتح الإعتماد"), order.lc_opening_date),
                (_("تاريخ إستلام الـ L/C"), order.lc_receipt_date),
                (_("طريقة الشحن"), order.shipping_method),
                (_("مدة التوريد بالأيام"), order.supply_duration_days),
                (_("بداية إحتساب مدة التوريد"), order.supply_start_date),
                (_("التاريخ المتوقع للتوريد"), order.expected_delivery_date),
                (_("تاريخ التوريد الفعلى"), order.actual_delivery_date),
                (_("مطلوب بحلول"), order.needed_by),
                (_("تاريخ إستلام مستندات الشحن"), order.shipping_docs_date),
                (_("تاريخ التخليص"), order.clearance_date),
                (_("رقم إذن الإضافة"), order.addition_permit_no),
                (_("مكان التوريد"), order.delivery_location),
                (_("موقف التوريد"), order.supply_status),
            ),
        },
        {
            "title": _("الصرف والشيك والتأمين"),
            "rows": rows(
                (_("تاريخ طلب الصرف"), order.payment_request_date),
                (_("تاريخ رد التأمين"), order.bond_refund_date),
                (_("رقم الشيك"), order.check_no),
                (_("إسم البنك"), order.bank_name),
                (_("تاريخ الشيك"), order.check_date),
            ),
        },
    ]
    return [s for s in sections if s["rows"]]


@login_required
def order_detail(request, pk):
    order = get_object_or_404(
        PurchaseOrder.objects.select_related("task_request", "vendor", "currency", "follower"),
        pk=pk,
    )
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "status":
            new_status = request.POST.get("status", "")
            if new_status in PurchaseOrder.Status.values:
                order.status = new_status
                order.save(update_fields=["status", "updated_at"])
                messages.success(
                    request, _("تم تحديث حالة أمر التوريد إلى: {}.").format(order.get_status_display())
                )
        elif action == "perfect_order":
            for field in PurchaseOrder.PERFECT_ORDER_FIELDS:
                setattr(order, field, field in request.POST)
            order.save(update_fields=[*PurchaseOrder.PERFECT_ORDER_FIELDS, "updated_at"])
            messages.success(request, _("تم تحديث تقييم أمر التوريد المثالي."))
        return redirect("purchasing:order_detail", pk=order.pk)

    perfect_items = [
        {
            "name": field,
            "label": PurchaseOrder._meta.get_field(field).verbose_name,
            "checked": bool(getattr(order, field)),
        }
        for field in PurchaseOrder.PERFECT_ORDER_FIELDS
    ]
    return render(
        request,
        "purchasing/order_detail.html",
        {
            "order": order,
            "sections": _po_sections(order),
            "perfect_items": perfect_items,
            "statuses": PurchaseOrder.Status.choices,
        },
    )
