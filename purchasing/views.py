from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import PurchaseOrderForm, VendorForm
from .models import PurchaseOrder, Vendor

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

    context = {
        "total_orders": total_orders,
        "open_count": open_count,
        "open_pct": round(open_count / total_orders * 100) if total_orders else 0,
        "committed": committed,
        "vendor_count": Vendor.objects.count(),
        "awaiting_count": counts.get(PurchaseOrder.Status.SUBMITTED, 0),
        "status_rows": status_rows,
        "recent_orders": orders.select_related("vendor")[:4],
    }
    return render(request, "purchasing/dashboard.html", context)


@login_required
def order_list(request):
    status = request.GET.get("status", "")
    orders = PurchaseOrder.objects.select_related("vendor")
    if status in PurchaseOrder.Status.values:
        orders = orders.filter(status=status)

    totals = {
        row["status"]: row
        for row in PurchaseOrder.objects.values("status").annotate(
            count=Count("id"), total=Sum("amount")
        )
    }
    all_statuses = [
        {
            "value": value,
            "label": label,
            "count": totals.get(value, {}).get("count", 0),
            "total": totals.get(value, {}).get("total") or 0,
        }
        for value, label in PurchaseOrder.Status.choices
    ]

    context = {
        "orders": orders,
        "statuses": all_statuses,
        "active_status": status,
        "open_total": PurchaseOrder.objects.filter(
            status__in=[
                PurchaseOrder.Status.DRAFT,
                PurchaseOrder.Status.SUBMITTED,
                PurchaseOrder.Status.APPROVED,
            ]
        ).aggregate(total=Sum("amount"))["total"]
        or 0,
    }
    return render(request, "purchasing/order_list.html", context)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(PurchaseOrder.objects.select_related("vendor"), pk=pk)
    return render(
        request,
        "purchasing/order_detail.html",
        {"order": order, "next_statuses": _next_statuses(order.status)},
    )


@login_required
def order_create(request):
    if request.method == "POST":
        form = PurchaseOrderForm(request.POST)
        if form.is_valid():
            order = form.save()
            messages.success(request, f"Purchase order {order.number} created.")
            return redirect(order)
    else:
        form = PurchaseOrderForm()
    return render(
        request,
        "purchasing/order_form.html",
        {
            "form": form,
            "title": "New purchase order",
            "cancel_url": reverse("purchasing:order_list"),
            "cancel_label": "Purchase orders",
        },
    )


@login_required
def order_transition(request, pk):
    """Move an order to its next allowed status (POST only)."""
    if request.method != "POST":
        return redirect("purchasing:order_detail", pk=pk)

    order = get_object_or_404(PurchaseOrder, pk=pk)
    target = request.POST.get("status", "")
    if target not in _next_statuses(order.status):
        messages.error(request, f"Cannot move {order.number} from {order.get_status_display()} to {target}.")
        return redirect(order)

    order.status = target
    order.save(update_fields=["status", "updated_at"])
    messages.success(request, f"{order.number} moved to {order.get_status_display()}.")
    return redirect(order)


@login_required
def vendor_list(request):
    vendors = Vendor.objects.annotate(
        order_count=Count("orders"),
        order_total=Sum("orders__amount"),
    )
    return render(request, "purchasing/vendor_list.html", {"vendors": vendors})


@login_required
def vendor_create(request):
    if request.method == "POST":
        form = VendorForm(request.POST)
        if form.is_valid():
            vendor = form.save()
            messages.success(request, f"Vendor {vendor.name} added.")
            return redirect("purchasing:vendor_list")
    else:
        form = VendorForm()
    return render(
        request,
        "purchasing/order_form.html",
        {
            "form": form,
            "title": "New vendor",
            "cancel_url": reverse("purchasing:vendor_list"),
            "cancel_label": "Vendors",
        },
    )


MODULE_PAGES = {
    "rfq": {
        "title": "RFQ",
        "description": "Requests for quotation, supplier responses, and award decisions.",
    },
    "foreign_purchasing": {
        "title": "Foreign Purchasing",
        "description": "Import orders, shipping terms, and foreign supplier coordination.",
    },
    "foreign_followup": {
        "title": "Foreign Follow-up",
        "description": "Shipment, customs, and delivery milestones for import orders.",
    },
    "local_followup": {
        "title": "Local Follow-up",
        "description": "Delivery and receipt tracking for local purchase orders.",
    },
    "market_purchasing": {
        "title": "Market Purchasing",
        "description": "Direct, on-market purchases with immediate pricing.",
    },
    "reports": {
        "title": "Reports",
        "description": "Operational and spend reports across purchasing activity.",
    },
    "statistics": {
        "title": "Statistics",
        "description": "Volume, value, and supplier performance metrics.",
    },
}


@login_required
def module_page(request, slug):
    page = MODULE_PAGES.get(slug)
    if page is None:
        raise Http404("Unknown module")
    return render(
        request,
        "purchasing/module.html",
        {**page, "slug": slug, "active_module": slug},
    )


def _next_statuses(current):
    """Allowed forward transitions for a purchase order."""
    transitions = {
        PurchaseOrder.Status.DRAFT: [PurchaseOrder.Status.SUBMITTED, PurchaseOrder.Status.CANCELLED],
        PurchaseOrder.Status.SUBMITTED: [PurchaseOrder.Status.APPROVED, PurchaseOrder.Status.CANCELLED],
        PurchaseOrder.Status.APPROVED: [PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED],
        PurchaseOrder.Status.RECEIVED: [],
        PurchaseOrder.Status.CANCELLED: [],
    }
    return transitions.get(current, [])
